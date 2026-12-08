import hashlib
import json
import math
import struct

def _pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k]=v
    return out

def _constant(v):
    raise ValueError(f"nonfinite constant: {v}")

def clean(v):
    if type(v) is float:
        if not math.isfinite(v):
            raise ValueError("nonfinite float")
        return 0.0 if v==0 else v
    if type(v) in (str,int,bool) or v is None:
        return v
    if isinstance(v,(list,tuple)):
        return [clean(x) for x in v]
    if type(v) is dict and all(type(k) is str for k in v):
        return {k:clean(x) for k,x in v.items()}
    raise ValueError("unsupported JSON value")

def loads(raw):
    return clean(json.loads(raw,object_pairs_hook=_pairs,parse_constant=_constant))

def canonical(v):
    return json.dumps(clean(v),sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")

def digest(namespace,*parts):
    h=hashlib.sha256()
    for part in (namespace,*parts):
        data=canonical(part)
        h.update(struct.pack(">Q",len(data)))
        h.update(data)
    return h.hexdigest()
