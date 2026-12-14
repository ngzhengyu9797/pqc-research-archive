#!/usr/bin/env python3
"""M1 note, section 1: the shifted-norm gcd on every solver refusal of the P3 trial (q = 16,760,833, N = 2048).
Replays the 83 proposal streams that contain a "gcd" refusal (the archived logs say which proposals), and for each refused
(f, g) computes the running gcd over n(g), n(f), n(f + g), n(f - g), stopping when it reaches 1.  Compared with the P4 class.
usage: FALCON_PY=... python3 dcrit_2048.py [processes]"""
import sys, os, json, glob
from math import sqrt, gcd
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); ex = os.path.join(here, "..", "extract"); sys.path.insert(0, os.environ["FALCON_PY"])
import numpy as np, ntrugen
N, Q = 2048, 16760833
def absnorm(f):
    while len(f) > 1: f = ntrugen.field_norm(f)
    return abs(int(f[0]))
def one(seed):
    alog = json.load(open(os.path.join(ex, "p3_trial", "p3_first_q%d_%d.json" % (Q, seed))))["proposal reasons, in order"]
    p4 = {r["proposal (1-based)"]: r for r in json.load(open(os.path.join(ex, "p4_refusals", "p4_refusals_q%d_%d.json" % (Q, seed))))}
    rng = np.random.default_rng(seed); sig = 1.17 * sqrt(Q / (2 * N)); out = []
    for idx in range(max(p4)):
        f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
        if alog[idx] != "gcd": continue
        assert idx + 1 in p4; ng = absnorm(g); d = ng; steps = [d.bit_length() if d > 10 ** 12 else d]; used = []
        for k in (0, 1, -1):
            if d == 1: break
            d = gcd(d, absnorm([x + k * y for x, y in zip(f, g)])); used.append(k); steps.append("%d bits" % d.bit_length() if d > 10 ** 12 else d)
        out.append({"seed": seed, "proposal": idx + 1, "P4 class": p4[idx + 1]["class"], "P4 a": p4[idx + 1].get("a"), "shifts used": used, "running gcd (after n(g), then each shift)": steps, "D_{0,1,-1}": d if d < 10 ** 12 else "%d bits" % d.bit_length(), "D even": d % 2 == 0})
    return out
if __name__ == "__main__":
    seeds = sorted(int(f.split("_")[-1][:-5]) for f in glob.glob(os.path.join(ex, "p4_refusals", "p4_refusals_q%d_*.json" % Q)))
    def _key(r): return r if isinstance(r, str) else None
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as p: rows = [r for rs in p.map(one, seeds) for r in rs]
    s = {"refusals": len(rows), "P4 solvable": sum(r["P4 class"] == "solvable" for r in rows), "of these D = 1": sum(r["P4 class"] == "solvable" and r["D_{0,1,-1}"] == 1 for r in rows),
         "P4 impossible mod 2": sum(r["P4 class"] == "impossible mod 2" for r in rows), "of these D even": sum(r["P4 class"] == "impossible mod 2" and r["D even"] for r in rows),
         "of these D exactly 2^k": sum(r["P4 class"] == "impossible mod 2" and isinstance(r["D_{0,1,-1}"], int) and r["D_{0,1,-1}"] & (r["D_{0,1,-1}"] - 1) == 0 for r in rows),
         "solvable: gcd(n(g), n(f), n(f+g)) > 1 (the shift a = 1 alone does not certify)": [[r["seed"], r["proposal"], r["P4 a"], r["running gcd (after n(g), then each shift)"]] for r in rows if r["P4 class"] == "solvable" and len(r["shifts used"]) == 3]}
    json.dump({"summary": s, "rows": rows}, open(os.path.join(here, "dcrit_2048.json"), "w"), indent=1); print(json.dumps(s, indent=1))
    for r in rows:
        if r["P4 class"] == "solvable": print(r)
