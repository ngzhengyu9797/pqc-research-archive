#!/usr/bin/env python3
"""N = 2048 pilot P2: exact reduction at every degree, one key (PILOT2_N2048.md).
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p2_solver.py seed [--f1] [--p1] [--cmp pickle]
Runs n2048.keygen_bounded under n2048_p2 from np.random.default_rng(seed) (--f1: after feas_2048.py's two self-test
draws), checks f G - g F = q in exact integers, reports the residual of every exact step (re-derived from the output),
the CPU time of the solver on the admitted (f, g) alone, and optionally
  --p1:  runs P1's solver (exact at 2, 4; binary64 loop with limit above) on the same (f, g): CPU time, same basis or not;
  --cmp: compares (f, g, F, G) with a stored key.
Key stored as $KEYDIR/key_<seed>.pickle (F1 stream: key_-<seed>.pickle)."""
import sys, os, json, time, pickle
import n2048_p2, n2048
from n2048 import eb, ntrugen, karamul
import numpy as np
a = sys.argv[1:]; seed = int(a[0]); N, Q = eb.N, eb.Q
log = []; rng = np.random.default_rng(seed)
if "--f1" in a: rng.integers(-100, 101, N); rng.integers(-100, 101, N)
t = time.process_time(); f, g, F, G, tries = n2048.keygen_bounded(rng, log); gen = time.process_time() - t
n2048_p2.RESID.clear(); n2048.STATS.clear(); n2048_p2.VERIFY = True; F2, G2 = [list(map(int, p)) for p in ntrugen.ntru_solve(f, g)]; assert (F2, G2) == (F, G)
resid = {}; 
for n, r in n2048_p2.RESID: resid[n] = max(resid.get(n, 0.0), r)
gaps = {n: gap for n, gap, _, _ in n2048.STATS}
n2048_p2.VERIFY = False; t = time.process_time(); F3, G3 = ntrugen.ntru_solve(f, g); p2s = time.process_time() - t; assert [list(map(int, p)) for p in (F3, G3)] == [F, G]
reasons = {}
for r in log: reasons[r.split(":")[0]] = reasons.get(r.split(":")[0], 0) + 1
out = {"seed": seed, "stream": "f1" if "--f1" in a else "direct", "N": N, "q": Q, "proposals": tries, "reasons": reasons, "f G - g F = q (exact)": [x - y for x, y in zip(karamul(f, G), karamul(g, F))] == [Q] + [0] * (N - 1),
       "max |F|, |G|": [max(map(abs, F)), max(map(abs, G))], "gs_norm / q": ntrugen.gs_norm(f, g, Q) / Q, "exact steps": len(n2048_p2.RESID), "max |residual| by degree (recomputed from the output)": {str(k): v for k, v in sorted(resid.items())},
       "gap bits by degree": {str(k): v for k, v in sorted(gaps.items())}, "generator CPU s (all proposals, with verification)": gen, "P2 solver CPU s on the admitted (f, g), no verification": p2s}
if "--p1" in a:
    n2048.EXACT_DEGREES = (2, 4); n2048.STATS.clear(); t = time.process_time()
    try: F1, G1 = ntrugen.ntru_solve(f, g); out["P1 solver"] = {"CPU s": time.process_time() - t, "same (F, G) as P2": [list(map(int, p)) for p in (F1, G1)] == [F, G]}
    except n2048.ReduceLimit as e: out["P1 solver"] = {"CPU s": time.process_time() - t, "refused": str(e)}
    out["P1 solver"]["passes by degree"] = {str(n): p for n, _, p, _ in n2048.STATS}; n2048.EXACT_DEGREES = n2048_p2.ALL_DEGREES
if "--cmp" in a:
    k = pickle.load(open(a[a.index("--cmp") + 1], "rb")); out["stored key " + a[a.index("--cmp") + 1].replace(os.path.expanduser("~"), "~")] = {"same f, g": [list(map(int, k[0])), list(map(int, k[1]))] == [f, g], "same F, G": [list(map(int, k[2])), list(map(int, k[3]))] == [F, G]}
h = [int(x) for x in eb.negmul(g, eb.polyinv(f))]
pickle.dump((f, g, F, G, h, tries), open(os.path.join(os.environ["KEYDIR"], "key_%d.pickle" % (seed if "--f1" not in a else -seed)), "wb"))
print(json.dumps(out))
