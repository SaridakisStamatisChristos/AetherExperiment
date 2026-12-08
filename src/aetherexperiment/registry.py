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
        if tuple(f.id for f in plan.factors)!=e.parameters or plan.metrics!=e.metrics:
            raise ValueError("evaluator contract mismatch")
        if e.id in {"arithmetic","seeded_noise","quadratic","factorial","block_response"} and any(f.kind not in ("integer","float") for f in plan.factors):
            raise ValueError("numeric evaluator requires numeric inputs")
        if e.id in {"diagnostic","category"}:
            allowed={"ok","fail","exit","delay"} if e.id=="diagnostic" else {"A","B"}
            if any(f.kind!="category" or not set(f.levels)<=allowed for f in plan.factors):
                raise ValueError("unsupported category")
        return e

def measurement(e,result,limit):
    if type(result) is not dict or set(result)-{m.id for m in e.metrics}:
        raise ValueError("unknown metric")
    for m in e.metrics:
        v=result.get(m.id)
        if v is None and not m.required:
            continue
        if type(v) not in (int,float) or (type(v) is int and v.bit_length()>1023) or not math.isfinite(v):
            raise ValueError(f"invalid required scalar: {m.id}")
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

def diagnostic(p,rng):
    import time
    action=p["action"]
    if action=="fail": raise RuntimeError("controlled diagnostic failure")
    if action=="exit":
        import os
        os._exit(7)
    if action=="delay": time.sleep(2.0)
    return {"y":1.0}

def category(p,rng):
    return {"y":int(p["category"]=="B")}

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
    return r
