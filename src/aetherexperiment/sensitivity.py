"""Local finite differences on admitted endpoints, not global sensitivity."""
from math import isfinite

def derivative(x,h,lo,hi,values,unit_x,unit_y):
    if not all(type(v) in (int,float) and isfinite(v) for v in (x,h,lo,hi)) or h<=0 or not lo<=x<=hi or x+h==x or x-h==x:
        raise ValueError("invalid or unrepresentable step")
    if unit_x=="unknown" or unit_y=="unknown": raise ValueError("unknown derivative units")
    def slope(step):
        if lo<=x-step and x+step<=hi:
            a,b=x-step,x+step;method="central"
        elif x+step<=hi:
            a,b=x,x+step;method="forward"
        elif lo<=x-step:
            a,b=x-step,x;method="backward"
        else: raise ValueError("no admitted finite-difference endpoints")
        if a==b or a not in values or b not in values or values[a] is None or values[b] is None:
            raise ValueError("missing or failed endpoint")
        v=(values[b]-values[a])/(b-a)
        if not isfinite(v): raise ArithmeticError("numerical_failure")
        return v,method
    estimate,method=slope(h)
    try: half,half_method=slope(h/2)
    except ValueError: half=None;half_method=None
    return {"derivative":estimate,"method":method,"step":h,"unit":f"{unit_y}/{unit_x}","half_step_derivative":half,"half_step_method":half_method,"step_difference":None if half is None else abs(half-estimate)}

def local_response(project,cid,factor,metric=None):
    """OAT baseline and level contrasts, with finite differences only on complete endpoints."""
    from .analysis import compare,moments
    from .registry import builtin_registry
    f=project.campaign(cid);p=f.plan
    if p.design.method!="oat":raise ValueError("OAT design required")
    metric=metric or p.primary_metric
    index=next((i for i,x in enumerate(p.factors) if x.id==factor),None)
    m=next((x for x in p.metrics if x.id==metric),None)
    if index is None or m is None:raise ValueError("unknown factor or metric")
    spec=p.factors[index];base=p.design.baseline
    stochastic=builtin_registry().validate(p).stochastic
    if stochastic and not p.design.paired:raise ValueError("stochastic sensitivity requires explicit pairing")
    groups={}
    for row in project.results(cid):
        params=row["spec"]["parameters"]
        if all(v==base[i] for i,v in enumerate(params) if i!=index):
            groups.setdefault(row["spec"]["point"],[]).append(row)
    baseline=next(k for k,rows in groups.items() if tuple(rows[0]["spec"]["parameters"])==base)
    contrasts=[];values={}
    for k,rows in groups.items():
        level=rows[0]["spec"]["parameters"][index]
        good=[r["result"][metric] for r in rows if r["state"]=="succeeded" and r["result"].get(metric) is not None]
        values[level]=moments(good)["mean"] if len(good)==len(rows) else None
        if k!=baseline:contrasts.append({"level":level,**compare(project,cid,baseline,k,metric,"paired" if stochastic else "descriptive")})
    eligible=spec.kind in ("integer","float") and spec.unit!="unknown" and m.unit!="unknown"
    derivatives=[]
    if eligible:
        x=base[index];lo=min(spec.levels);hi=max(spec.levels)
        for h in sorted({abs(k-x) for k in values if k!=x}):
            try:
                # The helper rejects missing endpoints and reports the step-halving limitation.
                derivatives.append(derivative(x,h,lo,hi,values,spec.unit,m.unit))
            except (ValueError,ArithmeticError):continue
    return {"factor":factor,"factor_unit":spec.unit,"metric":metric,"metric_unit":m.unit,"baseline":base[index],"contrasts":contrasts,"values":[{"level":k,"mean":v} for k,v in values.items()],"derivative_eligible":eligible,"derivatives":derivatives,"exploratory":True}

def compare_campaigns(project,left,right,metric=None):
    from .analysis import analyze
    a,b=project.campaign(left),project.campaign(right)
    metric=metric or a.plan.primary_metric
    ma=next((m for m in a.plan.metrics if m.id==metric),None)
    mb=next((m for m in b.plan.metrics if m.id==metric),None)
    if ma is None or mb is None or ma!=mb or a.plan.experimental_unit!=b.plan.experimental_unit:raise ValueError("incompatible measurement contract")
    x,y=analyze(project,left,metric),analyze(project,right,metric)
    av=(x["descriptive"] or {}).get("mean");bv=(y["descriptive"] or {}).get("mean")
    delta=None if av is None or bv is None else bv-av
    if delta is not None and not isfinite(delta):raise ArithmeticError("numerical_failure")
    return {"left":x,"right":y,"delta":delta,"relative_change":None if av in (None,0) or delta is None else delta/av,"interval":None,"exploratory":True,"warning":"Descriptive comparison only; cross-campaign independence or matching is not established."}
