import struct
import numpy as np
from .canonical import digest

def stream_id(namespace,entropy,*identity):
    if namespace not in {"design","order","evaluation","analysis"} or type(entropy) is not int or not 0<=entropy<2**256:
        raise ValueError("invalid RNG namespace or entropy")
    return digest("aetherexperiment/rng/v1",namespace,entropy,*identity)

def generator(fingerprint):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(struct.unpack(">8I",bytes.fromhex(fingerprint)))))
