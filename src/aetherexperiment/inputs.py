"""Explicit bounded local JSON numeric-series inputs; never executable."""
import hashlib
from pathlib import Path
from .canonical import loads
from .contracts import InputArtifact
from math import isfinite

MAX_INPUT=10*1024*1024
def validate_series(raw):
    if not 1<=len(raw)<=MAX_INPUT:raise ValueError("input byte bound")
    x=loads(raw)
    if type(x) is not list or not 1<=len(x)<=100000 or any(type(v) not in (int,float) or (type(v) is int and v.bit_length()>1023) or not isfinite(v) for v in x):
        raise ValueError("input must be a bounded finite numeric JSON array")
    return x
def describe(raw,identifier="series",unit="1"):
    validate_series(raw)
    return InputArtifact(id=identifier,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),unit=unit)
def read_input(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_INPUT+1)
    validate_series(raw);return raw
