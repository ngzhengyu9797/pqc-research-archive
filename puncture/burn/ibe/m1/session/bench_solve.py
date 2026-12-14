#!/usr/bin/env python3
"""End-to-end exact setup arithmetic at N = 2048, q = 16,760,833: the archive's P2 solver (exact reduction at all eleven
tower levels, falcon.py integer Karatsuba) as it is, against the same solver with only the negacyclic integer product
swapped for FLINT's fmpz_poly product (monkeypatched inside this process; no archive file is modified, no generator
change is proposed).  Same public proposal stream (seed below); the outputs (F, G) are compared for exact equality and
fG - gF = q is re-checked with FLINT.  P2_VERIFY=0 (the archive's own re-check doubles every step in both arms).
usage: P2_VERIFY=0 python3 bench_solve.py > out/bench_solve.json"""
import os, sys, time, json, cProfile, pstats, io, resource
os.environ.setdefault("P2_VERIFY", "0"); os.environ.setdefault("KEYDIR2048", "/tmp/m1_keys_unused")
EX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "extract")
sys.path.insert(0, "/home/ubuntu/repos/falcon.py"); sys.path.insert(0, EX)
os.environ.setdefault("Q2048", "16760833")
import numpy as np
import n2048_p2, n2048, ntrugen
from flint import fmpz_poly
SEED = 2026121603; Q = n2048.Qn
def find_pair():
    rng = np.random.default_rng(SEED); log = []
    f, g, F, G, tries = n2048.keygen_bounded(rng, log); return f, g, F, G, tries, log
def flint_mul(a, b):
    n = len(a); c = [int(x) for x in (fmpz_poly([int(x) for x in a]) * fmpz_poly([int(x) for x in b])).coeffs()]
    c += [0] * (2 * n - len(c)); return [c[i] - c[i + n] for i in range(n)]
out = {"seed": SEED, "q": Q}
pr = cProfile.Profile(); t = time.perf_counter(); pr.enable(); f, g, F, G, tries, log = find_pair(); pr.disable(); t_all = time.perf_counter() - t
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(14)
out["archive solver, whole keygen_bounded call"] = {"seconds": t_all, "proposals": tries, "log": log}
out["profile (cumulative, top 14)"] = [l.strip() for l in s.getvalue().splitlines() if "(" in l and "function calls" not in l][:14]
t = time.perf_counter(); F1, G1 = ntrugen.ntru_solve(f, g); t_solve = time.perf_counter() - t
out["archive solver, ntru_solve on the accepted pair only"] = {"seconds": t_solve, "equal to keygen output": [int(x) for x in F1] == F and [int(x) for x in G1] == G}
km, nm = ntrugen.karamul, n2048._nmul
ntrugen.karamul = flint_mul; n2048._nmul = flint_mul; n2048.karamul = flint_mul
t = time.perf_counter(); F2, G2 = ntrugen.ntru_solve(f, g); t_fl = time.perf_counter() - t
ntrugen.karamul, n2048._nmul, n2048.karamul = km, nm, km
P = fmpz_poly(f) * fmpz_poly([int(x) for x in G2]) - fmpz_poly(g) * fmpz_poly([int(x) for x in F2])
c = [int(x) for x in P.coeffs()]; c += [0] * (4096 - len(c)); red = [c[i] - c[i + 2048] for i in range(2048)]
out["same solver, FLINT product"] = {"seconds": t_fl, "speed-up": t_solve / t_fl,
     "(F, G) exactly equal to the archive's": [int(x) for x in F2] == F and [int(x) for x in G2] == G,
     "fG - gF = q rechecked": red == [Q] + [0] * 2047}
out["max RSS kB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(out, indent=1))
