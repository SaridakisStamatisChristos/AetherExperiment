"""Every shipped example is executed through the public CLI and independently checked."""
import json,sys,subprocess,math
from importlib.resources import files
from pathlib import Path
import numpy as np
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.canonical import canonical,digest
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential
from aetherexperiment.analysis import analyze,compare,factorial_effects
from aetherexperiment.sensitivity import local_response

COUNTS=[1,6,3,4,12,6,16,16,16,16,24,8,8,8,2,3,2,2,1]
def oracle(e,p,stream):
    if e=="arithmetic":return p[0]+p[1]
    if e=="quadratic":return p[0]**2
    if e in ("factorial","block_response"):return 10+2*p[0]-3*p[1]+4*p[0]*p[1]+(p[2] if len(p)==3 else 0)
    if e=="category":return int(p[0]=="B")
    if e=="damped":return p[0]*math.exp(-p[1]*p[2])
    if e=="series_mean":return 2*p[0]
    if e=="diagnostic":return None if p[0]=="fail" else 1.
    if e=="seeded_noise":
        from aetherexperiment.seeds import generator
        return float(p[0]+generator(stream).normal())
    raise AssertionError(e)

def verify_example(i,item,rows,analysis):
    assert len(rows)==COUNTS[i-1]
    for row in rows:
        expected=oracle(item["plan"]["evaluator"],row["spec"]["parameters"],row["spec"]["stream"])
        if expected is None:assert row["state"]=="failed" and row["result"] is None
        else:assert row["state"]=="succeeded" and math.isclose(row["result"]["y"],expected,rel_tol=1e-14,abs_tol=1e-14)
        if item["plan"]["evaluator"]=="damped":
            traj=row["result"]["_trajectory"];a,k,tmax=row["spec"]["parameters"]
            assert len(traj["rows"])==33 and all(math.isclose(y,a*math.exp(-k*t),rel_tol=1e-14) for t,y in traj["rows"])
    if i in (7,8,12):assert analysis["interval"] is not None
    if i in (1,2,3,4,5,6,9,10,15,16,17,18,19):assert analysis["interval"] is None
    if i==11:assert analysis["analysis_units"]==3 and analysis["interval"] is not None
    if i==9:
        coords=np.array([r["spec"]["coordinates"] for r in rows])
        assert all(sorted(np.floor(c*16).astype(int))==list(range(16)) for c in coords.T)
    if i in (10,11):
        assert all(0<=r["spec"]["coordinates"][0]<1 for r in rows)

def test_gallery_independent_sdk_oracles(tmp_path):
    root=files("aetherexperiment").joinpath("gallery")
    reports=[]
    for i in range(1,20):
        item=json.loads(root.joinpath(f"{i:02}.json").read_text())
        f=materialize(ResearchPlan.from_json(canonical(item["plan"])))
        with Project(tmp_path/str(i)) as p:
            if "example_input" in item:p.import_input(item["example_input"].encode())
            p.submit(f);rows=run_sequential(p,f.id);a=analyze(p,f.id)
            verify_example(i,item,rows,a)
            if i in (4,5):assert np.allclose([e["effect"] for e in factorial_effects(p,f.id)["effects"]],[4,-6,8])
            if i==13:assert math.isclose(compare(p,f.id,0,1)["delta"],1)
            if i==14:assert compare(p,f.id,0,1,mode="welch")["interval"] is not None
            if i==16:assert math.isclose(local_response(p,f.id,"x")["derivatives"][0]["derivative"],4)
            reports.append({"example":i,"campaign":f.id,"status":p.status(f.id),"hash":digest("gallery-observations",rows)})
    print("GALLERY_SDK",json.dumps(reports,sort_keys=True))

def cli_gallery(destination):
    root=files("aetherexperiment").joinpath("gallery");dest=Path(destination);dest.mkdir(parents=True,exist_ok=True)
    reports=[]
    for i in range(1,20):
        item=json.loads(root.joinpath(f"{i:02}.json").read_text());lab=dest/f"lab-{i}";plan=dest/f"plan-{i}.json";frozen=dest/f"frozen-{i}.json"
        plan.write_bytes(canonical(item["plan"]))
        def cli(*args,code=0):
            p=subprocess.run([sys.executable,"-m","aetherexperiment.cli",*map(str,args)],capture_output=True,text=True,cwd=dest)
            assert p.returncode==code,(i,args,p.returncode,p.stderr)
            return json.loads(p.stdout)
        if "example_input" in item:
            inp=dest/f"input-{i}.json";inp.write_text(item["example_input"],encoding="utf-8")
            cli("input",lab,inp)
        f=cli("plan",plan,"--out",frozen);cid=f["id"]
        run=cli("run",lab,frozen,"--workers",2,code=4 if i==17 else 0)
        rows=cli("results",lab,cid);a=cli("analyze",lab,cid)
        verify_example(i,item,rows,a)
        reports.append({"example":i,"name":item["name"],"campaign":cid,"status":run["status"],"hash":digest("gallery-observations",rows),"mean":a["descriptive"]["mean"],"interval":a["interval"]})
    return reports
