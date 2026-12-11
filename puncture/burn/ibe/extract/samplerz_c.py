#!/usr/bin/env python3
"""SamplerZ revision C ("route C" of IBE_BURN.md 3.5). Research prototype, not constant time (Python).

Difference from the pinned samplerz (falcon.py 5145a81, samplerz.py), and the only one:
    in berexp, with raw_shift = int(x * ILN2) computed exactly as in the pinned code,
    raw_shift >= 64  =>  the CURRENT PROPOSAL IS REJECTED and the sampling loop continues.
The pinned code instead saturates the shift at 63, which accepts such proposals with probability 2^-64 or 0.

Form of the change. The pinned berexp accepts iff a uniform 64-bit integer U (8 random bytes, most significant
first, read lazily) is below  zc = (approxexp(r, ccs) - 1) >> min(raw_shift, 63).  Revision C uses
    zc_C = zc AND mask,   mask = all-ones if raw_shift < 64 else 0,
and leaves the comparison untouched. With zc_C = 0 no U is below it, so the proposal is rejected by the SAME
comparison code as any other rejection: same reads from the randomness source as a pinned proposal whose zc has
a zero top byte, no extra branch, no early exit. A constant-time implementation computes mask without a branch
(e.g. mask = ((raw_shift - 64) >> 63) on a signed 64-bit shift count) and must keep the retry loop's iteration
law independent of secrets as in the pinned design; see IBE_BURN.md 3.6 for what was and was not assessed.

Everything else (basesampler, approxexp, the constants, the floating-point expressions, the order of calls to
randombytes) is imported from, or identical to, the pinned module.
"""
from math import floor
from os import urandom
import samplerz as _p            # pinned module (FALCON_PY on sys.path)
from samplerz import basesampler, approxexp, LN2, ILN2, INV_2SIGMA2, MAX_SIGMA

REVISION = "C-1 (2026-12-11): reject current proposal when raw_shift >= 64"

def berexp_c(x, ccs, randombytes=urandom):
    raw_shift = int(x * ILN2)
    r = x - raw_shift * LN2
    s = min(raw_shift, 63)
    mask = (1 << 64) - 1 if raw_shift < 64 else 0      # branch here; branch-free in a constant-time port
    z = ((approxexp(r, ccs) - 1) >> s) & mask
    for i in range(56, -8, -8):
        p = int.from_bytes(randombytes(1), "little")
        w = p - ((z >> i) & 0xFF)
        if w:
            break
    return (w < 0)

def samplerz(mu, sigma, sigmin, randombytes=urandom):
    """Inputs MUST satisfy 1 < sigmin <= sigma < MAX_SIGMA (binary64), as for the pinned code."""
    s = int(floor(mu))
    r = mu - s
    dss = 1 / (2 * sigma * sigma)
    ccs = sigmin / sigma
    while(1):
        z0 = basesampler(randombytes=randombytes)
        b = int.from_bytes(randombytes(1), "little")
        b &= 1
        z = b + (2 * b - 1) * z0
        x = ((z - r) ** 2) * dss
        x -= (z0 ** 2) * INV_2SIGMA2
        if berexp_c(x, ccs, randombytes=randombytes):
            return z + s
