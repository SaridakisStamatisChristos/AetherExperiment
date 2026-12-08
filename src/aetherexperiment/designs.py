"""Frozen design and schedule-independent trial identities."""
from itertools import product,combinations
from math import prod,log,exp,isfinite
from typing import Annotated,Literal
import numpy as np
from scipy.stats import qmc
import scipy
from pydantic import Field
from .contracts import Contract,ResearchPlan,TrialSpec
from .canonical import digest,canonical
from .seeds import stream_id,generator
from .registry import builtin_registry
from .constraints import admits

class Exclusion(Contract):
    source_ordinal:int
    parameters:tuple[bool|int|float|str,...]
    predicate:int

class FrozenCampaign(Contract):
    schema_version:Literal[1]=1
    id:str
    plan:ResearchPlan
    evaluator_code:str
    trials:tuple[TrialSpec,...]
    order:tuple[str,...]
    sampler_version:str
    manifest_digest:str
    exclusions:tuple[Exclusion,...]=()
    design_digest:str

def _transform(f,u):
    lo,hi=f.bounds
    if f.scale=="log":
        x=exp((1-u)*log(lo)+u*log(hi))
    else:
        x=(1-u)*lo+u*hi
    if not f.admits(x):
        raise ValueError("unrepresentable coordinate")
    return x

def _count(plan):
    d=plan.design
    fs=plan.factors
    if d.method in ("grid","oat","factorial","block"):
        if any(not f.levels for f in fs):
            raise ValueError("enumerated design requires levels")
        if d.method in ("factorial","block") and any(len(f.levels)!=2 for f in fs if f.role=="treatment"):
            raise ValueError("two-level treatment required")
        if any(f.role=="block" for f in fs) and d.method!="block":
            raise ValueError("block factors require block design")
        if d.method in ("factorial","block") and not any(f.role=="treatment" for f in fs):
            raise ValueError("coded design needs treatment factors")
        n=1+sum(len(f.levels)-1 for f in fs) if d.method=="oat" else prod(len(f.levels) for f in fs)
    else:
        n=d.size
    if n*d.replicates>plan.budget.max_trials:
        raise ValueError("trial budget exceeded before materialization")
    return n

def _grid(plan):
    d=plan.design
    fs=plan.factors
    if d.method=="oat":
        base=d.baseline
        yield base
        for i,f in enumerate(fs):
            for x in f.levels:
                if x!=base[i]:
                    yield (*base[:i],x,*base[i+1:])
    else:
        yield from product(*(f.levels for f in fs))

def _iid(plan,rng):
    for _ in range(plan.design.size):
        row=[]
        for f in plan.factors:
            if f.levels:
                i=int(rng.choice(len(f.levels),p=f.probabilities))
                row.append(f.levels[i])
            elif f.kind=="integer":
                lo,hi=f.bounds
                if lo<-(2**63) or hi>=2**63-1:
                    raise ValueError("integer sampler exceeds supported int64 range")
                row.append(int(rng.integers(lo,hi,endpoint=True)))
            else:
                row.append(_transform(f,float(rng.random())))
        yield tuple(row),()

def _qmc(plan,rng):
    fs=plan.factors
    sampled=[f for f in fs if f.role!="fixed"]
    if not sampled or any(f.kind!="float" or f.bounds is None for f in sampled):
        raise ValueError("QMC requires bounded continuous sampled factors")
    n=plan.design.size
    if plan.design.method=="sobol":
        if n&(n-1):
            raise ValueError("Sobol size must be a power of two")
        raw=qmc.Sobol(len(sampled),scramble=True,seed=rng).random_base2(n.bit_length()-1)
    else:
        raw=qmc.LatinHypercube(len(sampled),seed=rng).random(n)
    for coords in raw:
        it=iter(float(x) for x in coords)
        row=tuple(f.levels[0] if f.role=="fixed" else _transform(f,next(it)) for f in fs)
        yield row,tuple(float(x) for x in coords)

def materialize(plan,registry=None):
    registry=registry or builtin_registry()
    # SDK model_copy(update=...) bypasses Pydantic validators: revalidate at the admission boundary.
    plan=ResearchPlan.from_json(canonical(plan.model_dump(mode='json')))
    e=registry.validate(plan)
    d=plan.design
    n=_count(plan)
    if d.method=="oat" and not admits(d.constraints,{f.id:v for f,v in zip(plan.factors,d.baseline)})[0]:
        raise ValueError("OAT baseline excluded by constraint")
    if plan.analysis_family=="welch" and (d.paired or d.method not in ("grid","oat","factorial") or not e.stochastic):
        raise ValueError("Welch analysis requires independent stochastic treatment replicates")
    if plan.analysis_family=="paired" and (not e.stochastic or not d.paired):
        raise ValueError("paired inference requires stochastic paired replicates")
    if plan.analysis_family=="sensitivity" and d.method!="oat":
        raise ValueError("local sensitivity requires OAT design")
    if plan.analysis_family=="iid_mean" and (d.paired or (d.method!="iid" and (n!=1 or not e.stochastic))):
        raise ValueError("IID mean requires independent sampling or one stochastic treatment")
    # Operational worker/time ceilings are not scientific identity.
    spec=plan.model_dump(mode="json",exclude={"budget"})
    spec["design"].pop("randomize")
    sampler=f"numpy:{np.__version__};scipy:{scipy.__version__}"
    campaign=digest("aetherexperiment/campaign/v1",spec,e.code_identity,sampler)
    trials=[]
    exclusions=[]
    for rep in range(d.replicates):
        rng=generator(stream_id("design",plan.entropy,campaign,rep))
        if d.method in ("grid","oat","factorial","block"):
            rows=((row,()) for row in _grid(plan))
        elif d.method=="iid":
            rows=_iid(plan,rng)
        else:
            rows=_qmc(plan,rng)
        seen_qmc=[set() for f in plan.factors]
        for point,(row,coords) in enumerate(rows):
            if d.method in ("lhs","sobol"):
                for i,(factor,value) in enumerate(zip(plan.factors,row)):
                    if factor.role=="fixed":continue
                    if value in seen_qmc[i]:raise ValueError("distinct QMC strata collapse to identical physical values")
                    seen_qmc[i].add(value)
            if not all(f.admits(x) for f,x in zip(plan.factors,row)):
                raise ValueError("point outside domain")
            admitted,reason=admits(d.constraints,{f.id:v for f,v in zip(plan.factors,row)})
            if not admitted:
                if rep==0: exclusions.append(Exclusion(source_ordinal=point,parameters=row,predicate=reason))
                continue
            tid=digest("aetherexperiment/trial/v1",campaign,point,rep)
            pid=digest("aetherexperiment/point/v1",campaign,point,rep if d.method in ("iid","lhs","sobol") else None)
            block_levels=tuple(v for f,v in zip(plan.factors,row) if f.role=="block")
            block=digest("aetherexperiment/block/v1",campaign,rep,block_levels) if d.method=="block" else None
            codes=tuple((-1 if v==f.levels[0] else 1) for f,v in zip(plan.factors,row) if f.role=="treatment") if d.method in ("factorial","block") else ()
            pair=digest("aetherexperiment/pair/v1",campaign,rep,block) if d.paired else None
            stream=stream_id("evaluation",plan.entropy,pair or tid)
            trials.append(TrialSpec(id=tid,point=point,replicate=rep,parameters=row,stream=stream,pair=pair,point_id=pid,block=block,codes=codes,ordinal=point*d.replicates+rep,coordinates=coords,input_hashes=tuple(x.sha256 for x in plan.inputs)))
    trials.sort(key=lambda t:t.ordinal)
    if not trials or len(trials)!=(n-len(exclusions))*d.replicates or len({t.id for t in trials})!=len(trials):
        raise ValueError("design cardinality or identity mismatch")
    admitted_points={t.point for t in trials}
    if any(a not in admitted_points or b not in admitted_points for a,b in plan.contrast_points):
        raise ValueError("predeclared contrast references excluded or nonexistent point")
    if not d.paired and len({t.stream for t in trials})!=len(trials):
        raise ValueError("stream collision")
    order=[t.id for t in trials]
    if d.randomize or d.method=="block":
        rng=generator(stream_id("order",plan.entropy,campaign))
        if d.method=="block":
            order=[]
            for block_id in dict.fromkeys(t.block for t in trials):
                group=[t.id for t in trials if t.block==block_id]
                order.extend(group[int(i)] for i in rng.permutation(len(group)))
        else:
            order=[order[int(i)] for i in rng.permutation(len(order))]
    sampler=f"numpy:{np.__version__};scipy:{scipy.__version__}"
    payload=[t.model_dump(mode="json") for t in trials]
    design_digest=digest("aetherexperiment/design/v1",campaign,payload,[x.model_dump(mode="json") for x in exclusions],sampler)
    manifest=digest("aetherexperiment/manifest/v1",design_digest,order)
    return FrozenCampaign(id=campaign,plan=plan,evaluator_code=e.code_identity,trials=tuple(trials),order=tuple(order),sampler_version=sampler,manifest_digest=manifest,exclusions=tuple(exclusions),design_digest=design_digest)

def validate_frozen(frozen,registry=None):
    # Recompute structural identity without re-sampling imported raw coordinates.
    reg=registry or builtin_registry()
    e=reg.validate(frozen.plan)
    if e.code_identity!=frozen.evaluator_code:
        raise ValueError("evaluator code identity mismatch")
    expected=materialize(frozen.plan,reg)
    if canonical(expected.model_dump(mode="json"))!=canonical(frozen.model_dump(mode="json")):
        raise ValueError("frozen campaign differs from current sampler/evaluator")
    return frozen


def design_summary(frozen):
    """Report frozen design counts, explicit RNG group IDs and estimable coded terms."""
    plan=frozen.plan;d=plan.design
    names=[f.id for f in plan.factors if f.role=="treatment"]
    return {"method":d.method,"points_per_replicate":len(frozen.trials)//d.replicates,
            "replicates":d.replicates,"logical_trials":len(frozen.trials),
            "excluded_candidates":len(frozen.exclusions),"pair_groups":len({t.pair for t in frozen.trials if t.pair is not None}),
            "blocks":len({t.block for t in frozen.trials if t.block is not None}),
            "design_streams":[stream_id("design",plan.entropy,frozen.id,i) for i in range(d.replicates)],
            "order_stream":stream_id("order",plan.entropy,frozen.id),
            "estimable_terms":[list(term) for size in (1,2) for term in combinations(names,size)] if d.method in ("factorial","block") else [],
            "factors":[f.model_dump(mode="json") for f in plan.factors],
            "resource_estimate":{"logical_trials":len(frozen.trials),"maximum_result_bytes":len(frozen.trials)*plan.budget.result_bytes,
            "campaign_budget_s":plan.budget.campaign_s,"artifact_quota":plan.budget.artifact_bytes}}
