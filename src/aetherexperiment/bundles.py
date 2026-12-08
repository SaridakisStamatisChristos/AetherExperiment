"""Versioned neutral evidence ZIP. Verification is not execution or authenticity."""
import hashlib,zipfile,stat,re,os,uuid
from pathlib import Path
from .canonical import canonical,loads,digest
from .designs import FrozenCampaign,validate_frozen
from .seeds import stream_id
from .analysis import analyze
from .doctor import doctor
from .store import Project
from .scheduler import run_local

FIXED={"frozen.json","trials.json","attempts.json","analysis.json","environment.json"}
MAX_FILE=64*1024*1024
MAX_TOTAL=1100*1024*1024
MAX_ENTRIES=10020
BLOB=re.compile(r"(blobs|inputs)/[0-9a-f]{64}$")
HASH=re.compile(r"[0-9a-f]{64}$")
def sha(data): return hashlib.sha256(data).hexdigest()

def _path(name):
    if name not in FIXED and name!="manifest.json" and not BLOB.fullmatch(name): raise ValueError("unknown or unsafe ZIP entry")
    return name

def create_bundle(project,cid,destination):
    frozen=project.campaign(cid)
    dest=Path(destination)
    if dest.exists():raise ValueError("bundle destination exists")
    stage=dest.with_name(dest.name+".stage-"+uuid.uuid4().hex)
    rows=project.trials(cid);attempts=[]
    with project.scheduler_lock():
        rows=project.trials(cid);attempts=[]
        status=project.status(cid)
        for off in range(0,status["attempts"],1000):attempts.extend(project.attempts(cid,1000,off))
        data={"frozen.json":frozen.model_dump(mode="json"),"trials.json":rows,"attempts.json":attempts,"analysis.json":analyze(project,cid),"environment.json":doctor()}
        entries=[];total=0
        try:
            with zipfile.ZipFile(stage,"x",compression=zipfile.ZIP_STORED) as z:
                def put(name,raw):
                    nonlocal total
                    _path(name);total+=len(raw)
                    if len(raw)>MAX_FILE or total>MAX_TOTAL:raise ValueError("bundle budget exceeded")
                    z.writestr(name,raw);entries.append({"path":name,"bytes":len(raw),"sha256":sha(raw)})
                for name,obj in data.items():put(name,canonical(obj))
                for h in sorted({row["blob"] for row in rows if row["blob"]}):put("blobs/"+h,project.read_blob(h))
                for ref in sorted(frozen.plan.inputs,key=lambda x:x.sha256):
                    if "inputs/"+ref.sha256 not in {e["path"] for e in entries}:put("inputs/"+ref.sha256,project.read_blob(ref.sha256))
                manifest={"version":1,"campaign":cid,"design_digest":frozen.design_digest,"entries":entries,"replay_policy":"exact metadata; metric-specific atol/rtol; trajectory exact"}
                z.writestr("manifest.json",canonical(manifest))
            verify_bundle(stage)
            if dest.exists():raise ValueError("bundle destination exists")
            os.replace(stage,dest)
        finally:stage.unlink(missing_ok=True)
    return {"bundle":str(dest),"campaign":cid,"entries":len(entries),"sha256":sha(dest.read_bytes()) if dest.stat().st_size<=MAX_FILE else _file_sha(dest)}

def _file_sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def _read(z,info,limit):
    with z.open(info) as f:
        raw=f.read(limit+1)
        if len(raw)>limit or len(raw)!=info.file_size:raise ValueError("entry size mismatch")
        if f.read(1):raise ValueError("oversized entry")
    return raw

def _structure(f):
    plan=f.plan;spec=plan.model_dump(mode="json",exclude={"budget"});spec["design"].pop("randomize")
    if digest("aetherexperiment/campaign/v1",spec,f.evaluator_code,f.sampler_version)!=f.id:raise ValueError("campaign identity mismatch")
    ids=set();streams=set();ordinals=set()
    for trial in f.trials:
        if trial.id in ids or trial.id!=digest("aetherexperiment/trial/v1",f.id,trial.point,trial.replicate):raise ValueError("trial ID mismatch")
        ids.add(trial.id)
        if trial.ordinal in ordinals or trial.ordinal!=trial.point*plan.design.replicates+trial.replicate or trial.replicate>=plan.design.replicates:raise ValueError("invalid trial ordinal or replicate")
        ordinals.add(trial.ordinal)
        expected_pair=digest("aetherexperiment/pair/v1",f.id,trial.replicate,trial.block) if plan.design.paired else None
        if trial.pair!=expected_pair:raise ValueError("pair identity mismatch")
        if trial.input_hashes!=tuple(x.sha256 for x in plan.inputs):raise ValueError("trial input identity mismatch")
        if len(trial.parameters)!=len(plan.factors) or not all(a.admits(v) for a,v in zip(plan.factors,trial.parameters)):raise ValueError("trial outside domain")
        if trial.stream!=stream_id("evaluation",plan.entropy,trial.pair or trial.id):raise ValueError("stream mismatch")
        if not plan.design.paired and trial.stream in streams:raise ValueError("stream collision")
        streams.add(trial.stream)
    if not f.trials or len(f.trials)>plan.budget.max_trials or len(f.order)!=len(ids) or set(f.order)!=ids:raise ValueError("invalid trial ordering")
    d=digest("aetherexperiment/design/v1",f.id,[x.model_dump(mode="json") for x in f.trials],[x.model_dump(mode="json") for x in f.exclusions],f.sampler_version)
    if d!=f.design_digest or digest("aetherexperiment/manifest/v1",d,f.order)!=f.manifest_digest:raise ValueError("manifest digest mismatch")

def _load(path):
    try:
        with zipfile.ZipFile(path) as z:
            infos=z.infolist()
            if len(infos)>MAX_ENTRIES:raise ValueError("too many archive entries")
            by={};total=0
            for i in infos:
                name=_path(i.filename)
                mode=(i.external_attr>>16)&0xffff
                if stat.S_ISLNK(mode) or i.is_dir() or i.flag_bits&1 or i.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ValueError("unsupported ZIP entry type")
                if name.casefold() in by:raise ValueError("duplicate ZIP path")
                if i.file_size>MAX_FILE or (i.file_size>1024*1024 and i.file_size>200*max(1,i.compress_size)):raise ValueError("ZIP expansion bound")
                by[name.casefold()]=i;total+=i.file_size
            if total>MAX_TOTAL:raise ValueError("archive size limit")
            if "manifest.json" not in by:raise ValueError("missing manifest")
            manifest=loads(_read(z,by["manifest.json"],4*1024*1024))
            if set(manifest)!={"version","campaign","design_digest","entries","replay_policy"} or type(manifest["version"]) is not int or manifest["version"]!=1:raise ValueError("unsupported manifest")
            entries=manifest["entries"]
            if type(entries) is not list or len(entries)!=len(by)-1:raise ValueError("manifest inventory mismatch")
            seen=set();data={};blobs=set();inputs={}
            for e in entries:
                if set(e)!={"path","bytes","sha256"} or type(e["bytes"]) is not int or not isinstance(e["sha256"],str) or not HASH.fullmatch(e["sha256"]):raise ValueError("invalid manifest record")
                name=_path(e["path"])
                if name=="manifest.json" or name in seen or name not in by:raise ValueError("duplicate or missing manifest entry")
                seen.add(name);info=by[name]
                if info.file_size!=e["bytes"]:raise ValueError("entry length mismatch")
                raw=_read(z,info,MAX_FILE)
                if sha(raw)!=e["sha256"]:raise ValueError("entry digest mismatch")
                if name in FIXED:data[name]=loads(raw)
                else:
                    prefix,h=name.split("/")
                    if h!=e["sha256"] or len(raw)>10*1024*1024:raise ValueError("invalid content blob")
                    if prefix=="inputs":
                        from .inputs import validate_series
                        validate_series(raw);inputs[h]=len(raw)
                    else:loads(raw);blobs.add(h)
            if not FIXED<=seen:raise ValueError("missing required entry")
            frozen=FrozenCampaign.from_json(canonical(data["frozen.json"]));_structure(frozen)
            if inputs!={ref.sha256:ref.bytes for ref in frozen.plan.inputs}:raise ValueError("input inventory mismatch")
            if frozen.id!=manifest["campaign"] or frozen.design_digest!=manifest["design_digest"]:raise ValueError("bundle identity mismatch")
            trials=data["trials.json"];attempts=data["attempts.json"]
            if type(trials) is not list or [row["id"] for row in trials]!=list(frozen.order):raise ValueError("trial ledger mismatch")
            specs={t.id:t.model_dump(mode="json") for t in frozen.trials};last={};leases=set()
            for a in attempts:
                tid=a["trial"];ord=a["ordinal"]
                if tid not in specs or type(ord) is not int or ord!=(last.get(tid,{}).get("ordinal",0)+1) or a["lease"] in leases or a["status"] not in ("running","succeeded","failed","timed_out","cancelled","interrupted"):raise ValueError("attempt ledger mismatch")
                if last.get(tid,{}).get("status") in ("running","succeeded"):raise ValueError("invalid retry of active or succeeded trial")
                if ord>frozen.plan.budget.max_attempts:raise ValueError("attempt budget exceeded")
                last[tid]=a;leases.add(a["lease"])
            refs=set()
            for row in trials:
                tid=row["id"];latest=last.get(tid)
                control=row.get("control")
                if control is not None and (control!="cancelled before dispatch" or latest is not None):raise ValueError("invalid trial control state")
                expected_state="cancelled" if control else latest["status"] if latest else "queued"
                if canonical(row["spec"])!=canonical(specs[tid]) or row["state"]!=expected_state or row["attempt"]!=(latest["ordinal"] if latest else None):raise ValueError("logical trial state mismatch")
                if (row["blob"] is not None)!=(row["state"]=="succeeded"):raise ValueError("accepted observation mismatch")
                if row["blob"]:refs.add(row["blob"])
            if refs!=blobs:raise ValueError("result inventory mismatch")
            # Compatible evaluator results must satisfy the exact admitted schema, not merely JSON and hashes.
            from .registry import builtin_registry,measurement
            try:e=builtin_registry().validate(frozen.plan)
            except ValueError:e=None
            if e is not None and e.code_identity==frozen.evaluator_code:
                for h in refs:
                    measurement(e,loads(_read(z,by["blobs/"+h],frozen.plan.budget.result_bytes)),frozen.plan.budget.result_bytes)
            return frozen,trials,manifest
    except (zipfile.BadZipFile,RuntimeError,KeyError,TypeError,AttributeError) as e:raise ValueError(f"invalid research bundle: {e}") from e

def verify_bundle(path):
    frozen,rows,manifest=_load(path)
    try:validate_frozen(frozen);compatible=True;reason=None
    except ValueError as e:compatible=False;reason=str(e)
    return {"verified":True,"campaign":frozen.id,"entries":len(manifest["entries"]),"trials":len(rows),"replay_compatible":compatible,"verify_only_reason":reason,"authenticity":"not established by hashes","sha256":_file_sha(path)}

def replay_bundle(path,destination,workers=1):
    source_hash=_file_sha(path)
    frozen,original,manifest=_load(path)
    validate_frozen(frozen)
    if _file_sha(path)!=source_hash:raise ValueError("bundle changed during verification")
    dest=Path(destination)
    if dest.exists():raise ValueError("replay destination must be fresh")
    with Project(dest) as p:
        with zipfile.ZipFile(path) as z:
            for ref in frozen.plan.inputs:
                raw=_read(z,z.getinfo("inputs/"+ref.sha256),ref.bytes)
                if sha(raw)!=ref.sha256 or len(raw)!=ref.bytes:raise ValueError("input changed after verification")
                p.import_input(raw,ref.id,ref.unit)
        p.submit(frozen);run_local(p,frozen.id,workers)
        new={row["id"]:row for row in p.results(frozen.id)}
        rows=[]
        with zipfile.ZipFile(path) as z:
            import math
            for old in original:
                current=new[old["id"]]
                if old["state"]!=current["state"]:status="divergent"
                elif old["state"]!="succeeded":status="same_status"
                elif old["blob"]==current["blob"]:status="byte_identical"
                else:
                    raw=_read(z,z.getinfo("blobs/"+old["blob"]),frozen.plan.budget.result_bytes)
                    if sha(raw)!=old["blob"]:raise ValueError("bundle changed after verification")
                    before=loads(raw);after=current["result"]
                    ok=set(before)==set(after)
                    for m in frozen.plan.metrics:
                        a,b=before.get(m.id),after.get(m.id)
                        if (a is None)!=(b is None) or (a is not None and not math.isclose(a,b,abs_tol=m.atol,rel_tol=m.rtol)):ok=False
                    if before.get("_trajectory")!=after.get("_trajectory"):ok=False
                    status="within_tolerance" if ok else "divergent"
                rows.append({"trial":old["id"],"classification":status,"original_state":old["state"],"replay_state":current["state"]})
        if _file_sha(path)!=source_hash:raise ValueError("bundle changed during replay")
        report={"campaign":frozen.id,"divergences":sum(x["classification"]=="divergent" for x in rows),"trials":rows,"source_bundle_sha256":source_hash,"policy":manifest["replay_policy"]}
        p.record_replay(frozen.id,report)
    return report
