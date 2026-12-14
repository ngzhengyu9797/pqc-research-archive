#!/usr/bin/env python3
"""P3: the 4,096-call composition at N = 2048 in mpmath interval arithmetic (upper endpoints), from the regenerated
per-call certificate.  Reads cert_c1_128_128_16.json (regenerated in P3 with `cert_c1.py 128 128 16`; identical to the
archived file in every field but the running time) and recomputes what pilot_budget.py computes at 60 digits.
CONDITIONAL on: 3.7 (per-call bound, any input in the box; N does not enter), C0-C3 for the key (every call in the box),
3.10(a) and 3.11 read at N = 2048 (PILOT3_N2048.md section 4 lists where N and eta enter)."""
import json, os
from mpmath import iv, mp
iv.prec = 200; I = iv.mpf; here = os.path.dirname(os.path.abspath(__file__))
c = json.load(open(os.path.join(here, "cert_c1_128_128_16.json"))); assert c["certified"] and not c["enclosure_failures"] and c["order"] == 513
box = c["box"]; assert box["SIGMIN"] == 1.298280334344292 and box["STOP"] == 1.7773 and box["DC"] == 2.0 ** -23 and box["DS"] == 2.0 ** -24
N = 2048; CALLS = 2 * N; POOL = 131072 - 4; per_call = I(mp.mpf(c["lnR_513_per_call_upper_bound"]))     # binary64 endpoint, exact
hi = lambda x: float(mp.mpf(x.b) * (1 + mp.mpf(2) ** -52))
tau = I(mp.mpf(box["SIGMIN"])) / (1 + I(2) ** -24); x = iv.exp(-2 * iv.pi ** 2 * tau ** 2); eps = 2 * x / (1 - x ** 3)
out = {"N": N, "calls per extraction": CALLS, "pool extractions": POOL, "scalar calls in pool": POOL * CALLS,
       "per-call ln R_513 (regenerated certificate)": c["lnR_513_per_call_upper_bound"], "eps(tau_min) upper": hi(eps),
       "per-call target at N = 2048: 2^-8 / (POOL * CALLS)": hi(I(2) ** -8 / (POOL * CALLS)), "per-call bound / target, upper": hi(per_call * POOL * CALLS * 256)}
for Q in (16760833, 8380417):
    sig = I(mp.mpf(1.298280334344292 * 1.17)) * iv.sqrt(Q); xs = iv.exp(-2 * iv.pi ** 2 * sig ** 2); es = 2 * xs / (1 - xs ** 3)
    ratio = -CALLS * iv.log(1 - eps) + CALLS * iv.log(1 + es); per = CALLS * per_call + ratio; tot = POOL * per
    assert tot.b < mp.mpf(2) ** -8
    out["q = %d" % Q] = {"exact vs forward per extraction, upper": hi(ratio), "ln R_513 per extraction, upper": hi(per),
                         "pool: sampler, upper": hi(POOL * CALLS * per_call), "pool: exact vs forward, upper": hi(POOL * ratio),
                         "pool total ln R_513, upper": hi(tot), "share of 2^-8, upper": hi(tot * 256)}
g = iv.sqrt(2) * (1 + I(2) ** -49); s11 = sum(g ** j for j in range(11)); p = I(2) ** -1011
assert s11.b < 107 and (107 * p * I("1.01")).b < mp.mpf(2) ** -1004
out["underflow, eleven levels: sum_{j<11} (sqrt(2)(1+2^-49))^j, upper"] = hi(s11); out["107 p < 2^-1004 < ETA = 2^-1000"] = True
json.dump(out, open(os.path.join(here, "p3_budget.json"), "w"), indent=1); print(json.dumps(out, indent=1))
