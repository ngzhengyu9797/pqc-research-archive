#!/usr/bin/env python3
"""Exact output distribution of the pinned samplerz (falcon.py 5145a81) for given binary64 inputs, and its Renyi
divergence of order A from the ideal D_{Z, mu, sigma} at those same inputs.

One loop iteration of samplerz is a deterministic function of 72 table bits, one sign bit and 64 comparison
bits: BaseSampler returns z0 with probability read off RCDT / 2^72; berexp accepts iff a uniform 64-bit integer
is below (approxexp(r, ccs) - 1) >> s, so the acceptance probability is that integer / 2^64. The functions
below call the pinned approxexp and repeat samplerz's own floating-point expressions, so P is the exact law of
the code's output (assuming uniform random bytes). Evidence for the inputs tried, not a bound over all inputs.
usage: FALCON_PY=... python3 samplerz_exact.py [n_random] [trace.json ...]"""
import sys, os, json, random
from math import floor
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import samplerz as sz
import mpmath as mp
mp.mp.prec = 500
SIGMIN = 1.298280334344292
A = int(os.environ.get("ORDER", "512"))
PH = [1 - mp.mpf(sz.RCDT[0]) / 2**72] + [mp.mpf(sz.RCDT[k-1] - (sz.RCDT[k] if k < len(sz.RCDT) else 0)) / 2**72 for k in range(1, len(sz.RCDT) + 1)]
assert sum(PH) == 1
def actual(mu, sigma):
    s = int(floor(mu)); r = mu - s; dss = 1 / (2 * sigma * sigma); ccs = SIGMIN / sigma
    P = {}
    for z0 in range(len(PH)):
        for b in (0, 1):
            z = b + (2 * b - 1) * z0
            x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * sz.INV_2SIGMA2
            assert x >= 0, (mu, sigma, z, x)
            k = int(x * sz.ILN2); rr = x - k * sz.LN2; k = min(k, 63)
            zv = (sz.approxexp(rr, ccs) - 1) >> k
            assert 0 <= zv < 2**64
            P[z + s] = PH[z0] * zv / 2**65
    t = sum(P.values()); return {z: p / t for z, p in P.items()}, t
def ideal(mu, sigma, zs):
    mu, sigma = mp.mpf(mu), mp.mpf(sigma); c = int(floor(mu))
    w = lambda z: mp.exp(-(z - mu)**2 / (2 * sigma**2))
    tot = sum(w(z) for z in range(c - 80, c + 82))
    return {z: w(z) / tot for z in zs}
def lnR(mu, sigma):
    P, acc = actual(mu, sigma); Qd = ideal(mu, sigma, P)
    terms = {z: P[z]**A / Qd[z]**(A - 1) for z in P if P[z] > 0}
    core = max(abs(P[z] / Qd[z] - 1) for z in P if abs(z - mu) <= 6 * sigma)
    worst = max(P, key=lambda z: P[z] / Qd[z])
    return mp.log(sum(terms.values())) / (A - 1), core, float(P[worst] / Qd[worst] - 1), worst - int(floor(mu)), float(acc)
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rng = random.Random(1); inputs = []
    for _ in range(n):
        inputs.append((rng.uniform(-50000, 50000), rng.uniform(SIGMIN, SIGMIN * 1.17**2)))
    for e in (SIGMIN * (1 + 2**-40), SIGMIN * 1.17**2, 1.5):
        for m in (0.0, 0.5, 1 - 2**-30, 2**-30, 12345.25, -6635.961926308475):
            inputs.append((m, e))
    for p in sys.argv[2:]:
        tr = json.load(open(p)); inputs += [(float.fromhex(m), float.fromhex(s)) for m, s, _ in tr["calls"]]
    best = None; rows = []
    for mu, sg in inputs:
        l, core, wr, wz, acc = lnR(mu, sg); rows.append((l, core, wr, wz, acc, mu, sg))
    L = max(rows, key=lambda r: r[0]); C = max(rows, key=lambda r: r[1]); W = max(rows, key=lambda r: r[2])
    f = lambda r: {"log2_lnR": float(mp.log(abs(r[0]), 2)), "lnR_sign": int(mp.sign(r[0])), "core_relerr_log2": float(mp.log(r[1], 2)), "max_P/Q-1": r[2], "at_offset": r[3], "accept_rate": r[4], "mu": r[5], "sigma": r[6]}
    out = {"order": A, "inputs": len(rows), "largest_lnR": f(L), "largest_core_relative_error(|z-mu|<=6sigma)": f(C), "largest_ratio_excess": f(W),
           "accept_rate_min_max": [min(r[4] for r in rows), max(r[4] for r in rows)]}
    print(json.dumps(out, indent=1))
