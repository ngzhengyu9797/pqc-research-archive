#!/usr/bin/env python3
"""Retry path of SamplerZ revision C: exact per-iteration acceptance probability over a grid of binary64 inputs
(pinned and C), the law of the number of comparison bytes read, and an empirical count of iterations and bytes.
The per-iteration acceptance probability is exact for each input (integer arithmetic); the min/max is over the
grid tried, not a bound over all inputs. Python timings are not measured: the prototype is not constant time.
usage: FALCON_PY=... python3 retry_c.py"""
import sys, os, json, random
from fractions import Fraction as F
from math import floor, log2
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import samplerz as P, samplerz_c as C
SIGMIN = 1.298280334344292; TOP = 1.7772159496839013
R = P.RCDT
PH = [2**72 - R[0]] + [R[k-1] - (R[k] if k < len(R) else 0) for k in range(1, len(R) + 1)]
def acc(mu, sg):
    s = int(floor(mu)); r = mu - s; dss = 1 / (2 * sg * sg); ccs = SIGMIN / sg; ap = ac = 0; sat = 0
    for z0 in range(19):
        for b in (0, 1):
            z = b + (2 * b - 1) * z0
            x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * P.INV_2SIGMA2
            raw = int(x * P.ILN2); rr = x - raw * P.LN2
            zc = (P.approxexp(rr, ccs) - 1) >> min(raw, 63)
            ap += PH[z0] * zc
            if raw < 64: ac += PH[z0] * zc
            else: sat += PH[z0]
    return ap, ac, sat          # units of 2^-137; sat in units of 2^-73 (probability a proposal is masked)
rng = random.Random(5); rows = []
sigs = [SIGMIN + (TOP - SIGMIN) * i / 200 for i in range(201)] + [SIGMIN * (1 + 2**-40)]
mus = [i / 256 for i in range(256)] + [1 - 2**-30, 2**-30] + [rng.uniform(-50000, 50000) for _ in range(40)]
for sg in sigs:
    for mu in mus:
        rows.append(acc(mu, sg) + (mu, sg))
D = 2**137
pc = [r[1] for r in rows]; lo = min(rows, key=lambda r: r[1]); hi = max(rows, key=lambda r: r[1])
res = {"grid_inputs": len(rows),
       "accept_prob_C_min": float(F(lo[1], D)), "at_min": lo[3:], "accept_prob_C_max": float(F(hi[1], D)), "at_max": hi[3:],
       "max/min - 1": float(F(hi[1], lo[1]) - 1), "log2(max/min - 1)": log2(float(F(hi[1], lo[1]) - 1)),
       "expected_iterations_min_max": [float(F(D, hi[1])), float(F(D, lo[1]))],
       "largest_accept_prob_change_pinned_minus_C_log2": log2(max(float(F(r[0] - r[1], D)) for r in rows if r[0] > r[1])),
       "largest_prob_a_proposal_is_masked_log2": log2(max(float(F(r[2], 2**73)) for r in rows if r[2]))}
# comparison bytes: each byte p is uniform and the loop continues iff p equals the corresponding byte of zc,
# probability exactly 1/256 whatever zc is (zc = 0 included). So Pr[at least i+1 bytes read] = 256^-i, i < 8.
res["comparison_bytes_expected"] = float(sum(F(1, 256**i) for i in range(8)))
# empirical: iterations and bytes, identical streams through pinned and C
class Cnt:
    def __init__(self, seed): self.r = random.Random(seed); self.n = 0; self.it = 0
    def __call__(self, k):
        self.n += k; self.it += (k == 9); return self.r.randbytes(k)
N = 200000; it = by = 0; same = True; hist = {}
for i in range(N):
    mu = rng.uniform(-50000, 50000); sg = rng.uniform(SIGMIN, TOP)
    a = Cnt(i); b = Cnt(i); za = P.samplerz(mu, sg, SIGMIN, randombytes=a); zb = C.samplerz(mu, sg, SIGMIN, randombytes=b)
    same &= (za == zb and a.n == b.n and a.it == b.it); it += b.it; by += b.n; hist[b.it] = hist.get(b.it, 0) + 1
res["empirical"] = {"calls": N, "outputs_iterations_bytes_identical_to_pinned": same, "mean_iterations": it / N, "mean_bytes": by / N,
                    "bytes_per_iteration": by / it, "max_iterations": max(hist), "iteration_histogram": {str(k): hist[k] for k in sorted(hist)}}
print(json.dumps(res, indent=1))
