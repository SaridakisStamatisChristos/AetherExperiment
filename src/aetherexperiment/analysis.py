"""Design-aware analysis. Never use attempt history as a sample."""
from math import fsum,sqrt,isfinite
from statistics import mean as stable_mean, variance as stable_variance
from itertools import combinations
from collections import defaultdict,Counter
from scipy.stats import t as student
from .canonical import digest,canonical
from .registry import builtin_registry

def _finite(x):
    if not isfinite(x): raise ArithmeticError("numerical_failure")
    return x

def moments(values):
    ys=list(values)
    n=len(ys)
    if not n: return {"n":0,"mean":None,"variance":None,"se":None,"quantiles":None}
    if not all(type(x) in (int,float) and (type(x) is not int or x.bit_length()<=1023) and isfinite(x) for x in ys): raise ArithmeticError("nonfinite or unrepresentable observation")
    mean=_finite(stable_mean(ys))
    var=se=None
    if n>=2:
        var=_finite(stable_variance(ys))
        se=_finite(sqrt(var)/sqrt(n))
    ordered=sorted(ys)
    def quantile(p):
        h=(n-1)*p; i=int(h); j=min(i+1,n-1); f=h-i
        if i==j or f==0:return ordered[i]
        if ordered[i]==ordered[j]:return ordered[i]
        return _finite((1-f)*ordered[i]+f*ordered[j])
    return {"n":n,"mean":mean,"variance":var,"se":se,"quantiles":{str(p):quantile(p) for p in (0.,.25,.5,.75,1.)}}

def mean_interval(m,alpha=.05,minimum=2):
    if m["n"]<minimum or m["se"] is None: return None
    half=_finite(float(student.isf(alpha/2,m["n"]-1))*m["se"])
    return [_finite(m["mean"]-half),_finite(m["mean"]+half)]

def welch(a,b,alpha=.05,minimum=2):
    ma,mb=moments(a),moments(b)
    if not a or not b: return {"delta":None,"interval":None,"df":None,"reason":"missing group"}
    delta=_finite(ma["mean"]-mb["mean"])
    if min(ma["n"],mb["n"])<minimum: return {"delta":delta,"interval":None,"df":None,"reason":"insufficient independent units"}
    va=ma["variance"]/ma["n"]; vb=mb["variance"]/mb["n"]
    scale=max(va,vb)
    if scale==0: return {"delta":delta,"interval":[delta,delta],"df":None,"reason":"degenerate empirical variance; not proof of certainty"}
    x,y=va/scale,vb/scale
    df=(x+y)**2/(x*x/(ma["n"]-1)+y*y/(mb["n"]-1))
    se=_finite(sqrt(scale)*sqrt(x+y))
    half=_finite(float(student.isf(alpha/2,df))*se)
    return {"delta":delta,"interval":[_finite(delta-half),_finite(delta+half)],"df":df,"se":se,"reason":None}

def _metric(frozen,metric):
    m=next((x for x in frozen.plan.metrics if x.id==metric),None)
    if m is None: raise ValueError("unknown metric")
    return m

def _eligible(row,metric):
    return row["state"]=="succeeded" and row["result"] is not None and row["result"].get(metric) is not None

def validated_rows(project,frozen):
    """Reject silent row loss, duplicates and mutable/tampered trial identity."""
    expected={t.id:canonical(t.model_dump(mode="json")) for t in frozen.trials}
    rows=project.results(frozen.id)
    seen=set()
    for r in rows:
        tid=r["id"]
        if tid in seen or tid not in expected or canonical(r["spec"])!=expected[tid]:
            raise ValueError("logical observation identity mismatch")
        if (r["state"]=="succeeded")!=(r["result"] is not None and r["blob"] is not None):
            raise ValueError("logical observation state mismatch")
        seen.add(tid)
    if seen!=set(expected):raise ValueError("incomplete logical ledger")
    return sorted(rows,key=lambda r:r["spec"]["ordinal"])

def trial_set_digest(rows):
    return digest("aetherexperiment/analysis-input/v1",sorted((r["id"],r["state"],r["blob"]) for r in rows))

def analysis_plan_digest(plan):
    fields=("analysis_family","primary_metric","failure_policy","alpha","minimum_units","contrast_points","contrast_family_size","hypothesis")
    return digest("aetherexperiment/analysis-plan/v1",plan.model_dump(mode="json",include=set(fields)))

def analyze(project,cid,metric=None,point=None,registry=None):
    f=project.campaign(cid); p=f.plan
    metric=metric or p.primary_metric; m=_metric(f,metric)
    rows=validated_rows(project,f)
    if point is not None: rows=[r for r in rows if r["spec"]["point"]==point]
    if not rows: raise ValueError("empty trial selection")
    states=Counter(r["state"] for r in rows)
    included=[r for r in rows if _eligible(r,metric)]
    omitted=[{"trial":r["id"],"state":r["state"],"reason":"metric_missing" if r["state"]=="succeeded" else r["state"]} for r in rows if not _eligible(r,metric)]
    sample_type=p.design.method
    result={"schema_version":1,"campaign":cid,"plan_digest":f.design_digest,
        "trial_set_digest":trial_set_digest(rows),"analysis_plan_digest":analysis_plan_digest(p),
        "metric":m.model_dump(mode="json"),"sample_type":sample_type,"experimental_unit":p.experimental_unit,
        "planned":len(rows),"successful":states["succeeded"],"eligible":len(included),
        "failed":states["failed"]+states["timed_out"]+states["cancelled"],
        "incomplete":states["queued"]+states["running"]+states["interrupted"],"excluded":len(omitted),"metric_missing":sum(x["reason"]=="metric_missing" for x in omitted),
        "state_counts":dict(states),"omitted":omitted,"alpha":p.alpha,"interval":None,"warnings":[],
        "analysis_family":p.analysis_family,"quantile_method":"linear h=(n-1)p","algorithm":"design-aware/v2",
        "exploratory":bool(omitted and p.failure_policy=="exploratory_complete_case") or metric!=p.primary_metric or point is not None}
    vals=[r["result"][metric] for r in included]
    try:
        result["descriptive"]=moments(vals)
        cumulative=0;ecdf=[]
        for value,count in sorted(Counter(vals).items()):
            cumulative+=count;ecdf.append({"value":value,"count":count,"cdf":cumulative/len(vals)})
        result["empirical_cdf"]=ecdf
        unit_values=vals
        reason="design or plan does not justify IID interval"
        allow=False
        if p.design.method=="iid" and not p.design.paired and p.analysis_family=="iid_mean" and point is None:
            allow=True; reason=None
            result["interval_unit"]="independent sampled logical trial"
        elif p.design.method in ("grid","oat") and p.analysis_family=="iid_mean" and not p.design.paired and len({r["spec"]["point"] for r in rows})==1:
            allow=(registry or builtin_registry()).validate(p).stochastic
            if allow: reason=None;result["interval_unit"]="independent stochastic replication of one treatment"
        elif p.design.method in ("lhs","sobol") and p.analysis_family=="qmc_mean" and point is None:
            groups=defaultdict(list)
            for row in rows: groups[row["spec"]["replicate"]].append(row)
            means=[]
            for rep,group in sorted(groups.items()):
                if len(group)==p.design.size and all(_eligible(r,metric) for r in group):
                    means.append(moments([r["result"][metric] for r in group])["mean"])
            unit_values=means
            result["scramble_means"]=means
            result["interval_unit"]="independent randomized design mean"
            result["points_per_design"]=p.design.size
            allow=len(means)>=2
            reason=None if allow else "fewer than two complete independent randomized designs"
        result["analysis_units"]=len(unit_values) if allow or "interval_unit" in result else None
        if omitted:
            result["warnings"].append("Incomplete outcomes; descriptive estimates are conditional on success and may be biased.")
            if p.failure_policy=="withhold":
                allow=False;reason="planned outcomes missing; confirmatory interval withheld"
        if allow:
            unit_moments=moments(unit_values)
            result["estimand_summary"]=unit_moments
            result["interval"]=mean_interval(unit_moments,p.alpha,p.minimum_units)
            if result["interval"] is None: reason="insufficient independent analysis units"
            else:
                result["warnings"].append("Student interval assumes independent units and normality or adequate approximation.")
                if unit_moments["variance"]==0: result["warnings"].append("Degenerate empirical interval is not proof of no uncertainty.")
        result["interval_reason"]=reason
        ordered=sorted(rows,key=lambda r:r["spec"]["ordinal"])
        result["convergence"]=[]
        for i in sorted({min(len(ordered),2**k) for k in range(15)}):
            prefix=[r["result"][metric] for r in ordered[:i] if _eligible(r,metric)]
            result["convergence"].append({"n":i,"eligible":len(prefix),"mean":moments(prefix)["mean"] if prefix else None})
        result["convergence_order"]="canonical planned prefix, including missing outcomes; descriptive, not stopping rule"
    except (ArithmeticError,OverflowError,ValueError) as exc:
        result["descriptive"]=None;result["interval"]=None;result["interval_reason"]="numerical_failure"
        result["warnings"].append(str(exc));result["numerical_failure"]=True
    return result

def record_analysis(project,cid,metric=None,point=None,registry=None):
    f=project.campaign(cid)
    selected=[r for r in project.trials(cid) if point is None or r["spec"]["point"]==point]
    def cache_key(trial_digest):
        return digest("aetherexperiment/analysis-cache/v2",f.design_digest,metric or f.plan.primary_metric,point,trial_digest)
    key=cache_key(trial_set_digest(selected))
    cached=project.cached_analysis(key)
    if cached is not None:
        for row in selected:
            if row["blob"] is not None:project.read_blob(row["blob"])
        return cached
    result=analyze(project,cid,metric,point,registry)
    return {"id":project.cache_analysis(cid,result,cache_key(result["trial_set_digest"])),"analysis":result}

def factorial_effects(project,cid,metric=None):
    f=project.campaign(cid); metric=metric or f.plan.primary_metric
    _metric(f,metric)
    if f.plan.design.method not in ("factorial","block"): raise ValueError("requires complete coded design")
    rows=validated_rows(project,f)
    names=[x.id for x in f.plan.factors if x.role=="treatment"]
    groups=defaultdict(list);missing=[]
    for r in rows:
        key=tuple(r["spec"]["codes"])
        if not _eligible(r,metric): missing.append(r["id"])
        else: groups[key].append(r["result"][metric])
    expected=2**len(names)
    planned=Counter(tuple(r["spec"]["codes"]) for r in rows)
    coverage=[{"codes":list(k),"planned":n,"eligible":len(groups.get(k,[])),"missing":n-len(groups.get(k,[]))} for k,n in sorted(planned.items())]
    counts={str(k):len(groups.get(k,[])) for k in sorted(planned)}
    if missing or len(groups)!=expected or len(set(counts.values()))!=1:
        return {"available":False,"missing_trials":missing,"cell_counts":counts,"coverage":coverage,"effects":[]}
    cells={k:moments(v)["mean"] for k,v in groups.items()}
    effects=[]
    for size in (1,2):
        for idx in combinations(range(len(names)),size):
            scale=max(abs(v) for v in cells.values()) or 1.
            effect=_finite((2/expected)*fsum((v/scale)*_sign(k,idx) for k,v in cells.items())*scale)
            effects.append({"factors":[names[i] for i in idx],"effect":effect,"coefficient":effect/2})
    block_effects=[]
    if f.plan.design.method=="block":
        blocks=defaultdict(dict)
        for r in rows:
            key=tuple(r["spec"]["codes"])
            block=r["spec"]["block"]
            if block is None or key in blocks[block]:raise ValueError("invalid block membership")
            blocks[block][key]=r["result"][metric]
        if any(set(g)!=set(cells) for g in blocks.values()):return {"available":False,"reason":"incomplete blocks","effects":[],"cell_counts":counts}
        for bid,group in sorted(blocks.items()):
            scale=max(abs(v) for v in group.values()) or 1.
            values=[]
            for size in (1,2):
                for idx in combinations(range(len(names)),size):
                    values.append({"factors":[names[i] for i in idx],"effect":_finite((2/expected)*fsum((v/scale)*_sign(k,idx) for k,v in group.items())*scale)})
            block_effects.append({"block":bid,"effects":values})
    return {"available":True,"cell_counts":counts,"coverage":coverage,"cell_means":[{"codes":list(k),"mean":v,"replicates":len(groups[k])} for k,v in sorted(cells.items())],"intercept":moments(list(cells.values()))["mean"],"effects":effects,"block_effects":block_effects,"metric":metric,"levels":{x.id:list(x.levels) for x in f.plan.factors if x.role=="treatment"}}

def _sign(key,idx):
    out=1
    for i in idx: out*=key[i]
    return out

def compare(project,cid,baseline_point,treatment_point,metric=None,mode=None,registry=None):
    f=project.campaign(cid);p=f.plan;metric=metric or p.primary_metric
    m=_metric(f,metric)
    mode=mode or ("paired" if p.design.paired else "descriptive")
    if mode not in ("paired","welch","descriptive"): raise ValueError("unknown contrast")
    rows=validated_rows(project,f)
    base=[r for r in rows if r["spec"]["point"]==baseline_point]
    treat=[r for r in rows if r["spec"]["point"]==treatment_point]
    if not base or not treat: raise ValueError("unknown comparison point")
    if p.design.method in ("iid","lhs","sobol") and mode!="descriptive":
        raise ValueError("sampled points are not fixed replicated treatment groups")
    av=[r["result"][metric] for r in treat if _eligible(r,metric)]
    bv=[r["result"][metric] for r in base if _eligible(r,metric)]
    missing=len(base)+len(treat)-len(av)-len(bv)
    alpha=p.alpha/p.contrast_family_size
    declared=p.analysis_family==mode and metric==p.primary_metric and (baseline_point,treatment_point) in p.contrast_points
    out={"mode":mode,"metric":m.model_dump(mode="json"),"planned_baseline":len(base),"planned_treatment":len(treat),"eligible_baseline":len(bv),"eligible_treatment":len(av),"missing":missing,"interval":None,"exploratory":not declared or bool(missing and p.failure_policy=="exploratory_complete_case"),"alpha":alpha,"analysis_plan_digest":analysis_plan_digest(p),"baseline_point":baseline_point,"treatment_point":treatment_point,"direction":m.direction,"declared":declared}
    if mode=="paired":
        if not p.design.paired or baseline_point==treatment_point: raise ValueError("distinct declared paired groups required")
        def index(group):
            d={}
            for r in group:
                key=r["spec"]["pair"]
                if key is None or key in d: raise ValueError("missing/duplicate pair key")
                d[key]=r
            return d
        a,b=index(treat),index(base)
        if set(a)!=set(b): raise ValueError("pair keys mismatch")
        pairs=[k for k in sorted(a) if _eligible(a[k],metric) and _eligible(b[k],metric)]
        if any(a[k]["spec"]["stream"]!=b[k]["spec"]["stream"] for k in a): raise ValueError("pair stream mismatch")
        diffs=[_finite(a[k]["result"][metric]-b[k]["result"][metric]) for k in pairs]
        stats=moments(diffs)
        bv=[b[k]["result"][metric] for k in pairs]
        out.update({"delta":stats["mean"],"pair_count":len(pairs),"planned_pairs":len(a),"pair_summary":stats,"missing_pairs":sorted(set(a)-set(pairs))})
        if declared and (not missing or p.failure_policy=="exploratory_complete_case") and (registry or builtin_registry()).validate(p).stochastic:
            out["interval"]=mean_interval(stats,alpha,p.minimum_units)
    elif mode=="welch":
        if p.design.paired or baseline_point==treatment_point: raise ValueError("independent groups required")
        if not (registry or builtin_registry()).validate(p).stochastic: raise ValueError("deterministic treatment is not independent stochastic replication")
        if {r["spec"]["stream"] for r in base}&{r["spec"]["stream"] for r in treat}: raise ValueError("streams overlap")
        w=welch(av,bv,alpha,p.minimum_units);out.update(w)
        if not declared or (missing and p.failure_policy=="withhold"): out["interval"]=None
    else:
        out["delta"]=_finite(moments(av)["mean"]-moments(bv)["mean"]) if av and bv else None
    baseline=moments(bv)["mean"]
    out["relative_change"]=None if baseline in (None,0) or out["delta"] is None else _finite(out["delta"]/baseline)
    if missing: out["warning"]="Missing outcomes; complete-case contrast may be biased."
    if out["interval"] is None: out["interval_reason"]="insufficient or ineligible independent units, missing outcomes, or undeclared contrast"
    return out


def revise_analysis(project,cid,parent_id,metric=None,point=None,note=""):
    """An immutable exploratory descendant; the frozen plan and original result stay unchanged."""
    if type(note) is not str or len(note)>4096:raise ValueError("invalid analysis revision note")
    row=project.db.execute("SELECT campaign,body FROM analyses WHERE id=?",(parent_id,)).fetchone()
    if row is None or row[0]!=cid:raise ValueError("unknown analysis parent for campaign")
    from .canonical import loads
    parent=loads(row[1])
    result=analyze(project,cid,metric or parent["metric"]["id"],point)
    result.update({"exploratory":True,"parent_analysis":parent_id,"revision_note":note,"interval":None,"interval_reason":"post-hoc analysis revision; confirmatory interval withheld","revision_kind":"exploratory"})
    return {"id":project.cache_analysis(cid,result),"analysis":result}
