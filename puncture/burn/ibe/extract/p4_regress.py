#!/usr/bin/env python3
"""P4 regression case: seed 2026121894, proposal 12 at q = 16,760,833 (found by Astra; reproduced by p4_refusals.py).
A proposal that passes the norm and invertibility tests, that the P3 solver REFUSES (gcd of the absolute norms = 12289),
and that is solvable: h = f + g is accepted by the same solver.  NOT a key of the P3/P4 generator (the solver predicate is
unchanged and still refuses it); kept because its C3 bound is the closest to 2^-23 seen so far on a mathematically valid
basis.  Everything is rebuilt from the seed; setup is the common setup v1.
usage: FALCON_PY=... SETUP_N=2048 Q2048=16760833 python3 p4_regress.py [n_ids]"""
import sys, os, json, time
a_ = sys.argv[:]; sys.argv = sys.argv[:1]
import setup_v1 as v1, n2048
import numpy as np, extract_e1 as e1
from setup_v1 import eb, rc, N, Q
from n2048 import ntrugen
from math import sqrt, gcd
SEED, PROP = 2026121894, 12; assert (N, Q) == (2048, 16760833); nid = int(a_[1]) if len(a_) > 1 else 8
rng = np.random.default_rng(SEED); sig = 1.17 * sqrt(Q / (2 * N))
for idx in range(PROP):
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
res = {"seed": SEED, "proposal (1-based)": PROP, "q": Q, "setup": v1.SETUP_VERSION}
res["norm test passes"] = bool(ntrugen.gs_norm(f, g, Q) <= (1.17 ** 2) * Q); res["f, g invertible mod q"] = [bool(eb.invertible(f)), bool(eb.invertible(g))]
try: ntrugen.ntru_solve(f, g); res["P3 solver on (f, g)"] = "returned"
except ValueError as e: res["P3 solver on (f, g)"] = "refused (%s)" % (str(e)[:60] or type(e).__name__)
def absnorm(p):
    while len(p) > 1: p = ntrugen.field_norm(p)
    return p[0]
res["gcd(N(f), N(g))"] = gcd(absnorm(f), absnorm(g)); res["f(1), g(1) parity"] = [sum(f) % 2, sum(g) % 2]
h = [x + y for x, y in zip(f, g)]; U, G = ntrugen.ntru_solve(h, g)                      # a = 1
F = [int(u) - int(v) for u, v in zip(U, G)]; G = [int(v) for v in G]; F, G = n2048.reduce_exact(f, g, F, G); F = [int(c) for c in F]; G = [int(c) for c in G]
res["f G - g F == q (exact integers)"] = [x - y for x, y in zip(n2048.karamul(f, G), n2048.karamul(g, F))] == [Q] + [0] * (N - 1)
num, det = n2048.projection(f, g, F, G); res["final residual in [-1/2, 1/2)"] = all(-det <= 2 * x < det for x in num)
t = time.perf_counter(); st, rec = v1.classify((f, g, F, G)); rec["setup_s"] = time.perf_counter() - t; res["setup v1"] = rec
if st:
    res["C3 room, bits"] = -23 - rec["cert"]["centre_bound_log2"]; hk = [int(x) for x in eb.negmul(g, eb.polyinv(f))]; ok = True
    for i in range(nid):
        c = eb.hid(i); s1, s2 = e1.extract(st, c)[:2]; ok &= not any((x + y - w) % Q for x, y, w in zip(s1, rc.exmul(s2, hk), c))
    res["extractions"] = nid; res["exact preimage relation, all"] = bool(ok)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p4_regress_2026121894_12.json"), "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str))
