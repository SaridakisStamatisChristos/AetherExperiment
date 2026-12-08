"""Local finite differences on admitted endpoints, not global sensitivity."""
from math import isfinite
from fractions import Fraction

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
        v=float((Fraction(values[b])-Fraction(values[a]))/(Fraction(b)-Fraction(a)))
        if not isfinite(v): raise ArithmeticError("numerical_failure")
        return v,method
    estimate,method=slope(h)
    half_reason=None
    try: half,half_method=slope(h/2)
    except (ValueError,ArithmeticError) as exc: half=None;half_method=None;half_reason=str(exc)
    return {"derivative":estimate,"method":method,"step":h,"unit":f"{unit_y}/{unit_x}","half_step_derivative":half,"half_step_method":half_method,"half_step_reason":half_reason,"step_difference":None if half is None else abs(half-estimate)}

def local_response(project,cid,factor,metric=None,registry=None):
    """OAT baseline and level contrasts, with finite differences only on complete endpoints."""
    from .analysis import compare,moments,validated_rows
    from .registry import builtin_registry
    f=project.campaign(cid);p=f.plan
    if p.design.method!="oat":raise ValueError("OAT design required")
    metric=metric or p.primary_metric
    index=next((i for i,x in enumerate(p.factors) if x.id==factor),None)
    m=next((x for x in p.metrics if x.id==metric),None)
    if index is None or m is None:raise ValueError("unknown factor or metric")
    spec=p.factors[index];base=p.design.baseline
    stochastic=(registry or builtin_registry()).validate(p).stochastic
    if stochastic and not p.design.paired:raise ValueError("stochastic sensitivity requires explicit pairing")
    groups={}
    for row in validated_rows(project,f):
        params=row["spec"]["parameters"]
        if all(v==base[i] for i,v in enumerate(params) if i!=index):
            groups.setdefault(row["spec"]["point"],[]).append(row)
    baseline=next(k for k,rows in groups.items() if tuple(rows[0]["spec"]["parameters"])==base)
    contrasts=[];values={};paired_values={}
    for k,rows in groups.items():
        level=rows[0]["spec"]["parameters"][index]
        good=[r["result"][metric] for r in rows if r["state"]=="succeeded" and r["result"].get(metric) is not None]
        values[level]=moments(good)["mean"] if len(good)==len(rows) else None
        if k!=baseline:
            contrast=compare(project,cid,baseline,k,metric,"paired" if stochastic else "descriptive",registry)
            contrasts.append({"level":level,**contrast})
            if stochastic:paired_values[level]=contrast["delta"] if contrast["missing"]==0 else None
        elif stochastic:paired_values[level]=0. if values[level] is not None else None
    eligible=spec.kind in ("integer","float") and spec.unit!="unknown" and m.unit!="unknown"
    derivatives=[];rejected_steps=[]
    if eligible:
        x=base[index];lo=min(spec.levels);hi=max(spec.levels)
        for h in sorted({abs(k-x) for k in values if k!=x}):
            try:
                # The helper rejects missing endpoints and reports the step-halving limitation.
                derivatives.append(derivative(x,h,lo,hi,paired_values if stochastic else values,spec.unit,m.unit))
            except (ValueError,ArithmeticError) as exc:rejected_steps.append({"step":h,"reason":str(exc)})
    return {"factor":factor,"factor_unit":spec.unit,"metric":metric,"metric_unit":m.unit,"baseline":base[index],"contrasts":contrasts,"values":[{"level":k,"mean":v} for k,v in values.items()],"derivative_eligible":eligible,"derivatives":derivatives,"rejected_steps":rejected_steps,"derivative_basis":"complete paired differences" if stochastic else "complete cell means","exploratory":True}

def compare_campaigns(project,left,right,metric=None,mode="descriptive"):
    if mode!="descriptive":raise ValueError("cross-campaign pair identity is not established; use within-campaign declared contrasts")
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
    from .visualization import chart_data
    left_chart,right_chart=chart_data(project,left,metric),chart_data(project,right,metric)
    values=[p["value"] for c in (left_chart,right_chart) for p in c["points"] if p["value"] is not None]
    scale=[min(values),max(values)] if values else None
    # Retain exact chart digests; shared display scale is a separate comparison field.
    return {"left":x,"right":y,"left_chart":left_chart,"right_chart":right_chart,"shared_color_scale":scale,"pair_diagnostics":{"matching":"not established across distinct campaigns; no paired interval","same_campaign":left==right,"left_missing":x["excluded"],"right_missing":y["excluded"]},"delta":delta,"relative_change":None if av in (None,0) or delta is None else delta/av,"interval":None,"exploratory":True,"warning":"Descriptive comparison only; cross-campaign independence or matching is not established."}
