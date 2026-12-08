"""Bounded typed expression interpreter; no dynamic code execution."""
import operator
import math

OPS={"add":operator.add,"sub":operator.sub,"mul":operator.mul}
CMP={"eq":operator.eq,"ne":operator.ne,"lt":operator.lt,"le":operator.le,"gt":operator.gt,"ge":operator.ge}

def _evaluate(expr,params,depth,count):
    count[0]+=1
    if depth>8 or count[0]>64:
        raise ValueError("constraint AST budget exceeded")
    if expr.op=="factor":
        if expr.factor not in params: raise ValueError("unknown constraint factor")
        return params[expr.factor]
    if expr.op=="constant": return expr.value
    a,b=(_evaluate(x,params,depth+1,count) for x in expr.args)
    if type(a) not in (int,float) or type(b) not in (int,float):
        raise ValueError("arithmetic constraint needs numeric operands")
    out=OPS[expr.op](a,b)
    if (type(out) is float and not math.isfinite(out)) or (type(out) is int and out.bit_length()>4096):
        raise ValueError("constraint arithmetic overflow")
    return out

def admits(predicates,params):
    for i,p in enumerate(predicates):
        count=[0]
        a=_evaluate(p.left,params,0,count)
        b=_evaluate(p.right,params,0,count)
        numeric=type(a) in (int,float) and type(b) in (int,float)
        if not numeric and (type(a) is not type(b) or p.op not in ("eq","ne")):
            raise ValueError("incompatible constraint operands")
        if not CMP[p.op](a,b): return False,i
    return True,None
