from dataclasses import dataclass
from typing import Callable
import math
from .contracts import MetricSpec
from .canonical import canonical

@dataclass(frozen=True)
class Evaluator:
    id:str
    version:str
    parameters:tuple[str,...]
    metrics:tuple[MetricSpec,...]
    stochastic:bool
    code_identity:str
    function:Callable
    trajectory:bool=False
    inputs:tuple[str,...]=()

class Registry:
    def __init__(self):
        self._items={}
    def register(self,e):
        if e.id in self._items or not e.version or not e.code_identity or not callable(e.function):
            raise ValueError("duplicate or invalid evaluator")
        self._items[e.id]=e
    def get(self,name,version):
        e=self._items.get(name)
        if e is None or e.version!=version:
            raise ValueError("unresolved evaluator ID/version")
        return e
    def list(self):
        return tuple(self._items[k] for k in sorted(self._items))
    def validate(self,plan):
        e=self.get(plan.evaluator,plan.evaluator_version)
        scientific=lambda m:m.model_dump(exclude={"direction","atol","rtol"})
        if tuple(f.id for f in plan.factors)!=e.parameters or tuple(map(scientific,plan.metrics))!=tuple(map(scientific,e.metrics)) or tuple(x.id for x in plan.inputs)!=e.inputs:
            raise ValueError("evaluator contract mismatch")
        if e.id in {"arithmetic","seeded_noise","quadratic","factorial","block_response"} and any(f.kind not in ("integer","float") for f in plan.factors):
            raise ValueError("numeric evaluator requires numeric inputs")
        if e.id in {"diagnostic","category"}:
            allowed={"ok","fail","exit","delay"} if e.id=="diagnostic" else {"A","B"}
            if any(f.kind!="category" or not set(f.levels)<=allowed for f in plan.factors):
                raise ValueError("unsupported category")
        if e.id=="damped":
            if any(f.kind not in ("integer","float") for f in plan.factors):
                raise ValueError("damped trajectory requires numeric inputs")
            if tuple(f.unit for f in plan.factors)!=("1","1/s","s"):
                raise ValueError("damped input units must be 1, 1/s, s")
            if any((min(f.levels) if f.levels else f.bounds[0])<0 for f in plan.factors):
                raise ValueError("damped inputs must be nonnegative")
        if e.id=="series_mean" and (plan.inputs[0].unit!="1" or plan.factors[0].kind not in ("integer","float") or plan.factors[0].unit!="1"):
            raise ValueError("series_mean requires dimensionless numeric factor and input")
        return e

def measurement(e,result,limit):
    if type(result) is not dict or set(result)-({m.id for m in e.metrics}|({"_trajectory"} if e.trajectory else set())):
        raise ValueError("unknown metric")
    for m in e.metrics:
        v=result.get(m.id)
        if v is None and not m.required:
            continue
        if type(v) not in (int,float) or (type(v) is int and v.bit_length()>1023) or not math.isfinite(v):
            raise ValueError(f"invalid required scalar: {m.id}")
        if (m.minimum is not None and v<m.minimum) or (m.maximum is not None and v>m.maximum):
            raise ValueError(f"metric outside declared range: {m.id}")
    if e.trajectory:
        t=result.get("_trajectory")
        if type(t) is not dict or set(t)!={"columns","units","rows"} or t["columns"]!=["t","y"] or t["units"]!=["s","1"] or type(t["rows"]) is not list or not 1<=len(t["rows"])<=10000:
            raise ValueError("invalid trajectory schema")
        previous=-1
        for row in t["rows"]:
            if type(row) is not list or len(row)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in row) or row[0]<0 or row[0]<previous:
                raise ValueError("invalid trajectory row")
            previous=row[0]
    if len(canonical(result))>limit:
        raise ValueError("oversized result")
    return result

def arithmetic(p,rng):
    return {"y":p["a"]+p["b"]}
def seeded_noise(p,rng):
    return {"y":float(p["x"]+rng.normal())}
def quadratic(p,rng):
    return {"y":float(p["x"]**2)}
def factorial(p,rng):
    x,y=p["x1"],p["x2"]
    return {"y":10+2*x-3*y+4*x*y}

def block_response(p,rng):
    return {"y":factorial(p,rng)["y"]+p["offset"]}

def diagnostic(p,rng,cancel=None):
    import time
    action=p["action"]
    if action=="fail": raise RuntimeError("controlled diagnostic failure")
    if action=="exit":
        import os
        os._exit(7)
    if action=="delay":
        if cancel is not None and cancel.wait(2.0): raise InterruptedError("cooperative cancellation")
        if cancel is None: time.sleep(2.0)
    return {"y":1.0}

def damped(p,rng):
    a,k,tmax=(float(p[x]) for x in ("a","k","tmax"))
    rows=[]
    for i in range(33):
        t=tmax*(i/32)
        rows.append([t,a*math.exp(-k*t)])
    return {"y":rows[-1][1],"_trajectory":{"columns":["t","y"],"units":["s","1"],"rows":rows}}

def category(p,rng):
    return {"y":int(p["category"]=="B")}

def series_mean(p,rng,inputs):
    from statistics import mean
    return {"y":float(mean(inputs["series"])*p["scale"])}

def builtin_registry():
    import hashlib
    from pathlib import Path
    code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    r=Registry()
    for name,args,func,stoch,definition in [
        ("arithmetic",("a","b"),arithmetic,False,"a+b"),
        ("seeded_noise",("x",),seeded_noise,True,"x+normal(0,1)"),
        ("quadratic",("x",),quadratic,False,"x squared"),
        ("factorial",("x1","x2"),factorial,False,"10+2*x1-3*x2+4*x1*x2"),
        ("block_response",("x1","x2","offset"),block_response,False,"10+2*x1-3*x2+4*x1*x2+offset"),
        ("diagnostic",("action",),diagnostic,False,"diagnostic only"),
        ("category",("category",),category,False,"indicator(category=B)")]:
        r.register(Evaluator(name,"1",args,(MetricSpec(id="y",unit="1",definition=definition),),stoch,code,func))
    r.register(Evaluator("damped","1",("a","k","tmax"),(MetricSpec(id="y",unit="1",definition="a exp(-k tmax)"),),False,code,damped,True))
    r.register(Evaluator("series_mean","1",("scale",),(MetricSpec(id="y",unit="1",definition="mean(series)*scale"),),False,code,series_mean,False,("series",)))
    return r
