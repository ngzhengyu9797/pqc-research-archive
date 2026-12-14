#!/usr/bin/env python3
"""M1 supplement (post-freeze, after Devin Review of PR #3): the predeclared comparison (iii) of FROZEN_DERIVATION.md C.3
"pass x {12289 | n(f)}" was never tabulated, because exp_gs.py records 12289 only when it divides gcd(n(f), n(g)).
This script replays the same 16 streams (same seeds, same stopping rule), asserts that every norm-pass bit equals the
stored record, and tabulates  A = {12289 | n(f)}  (f has a root of x^2048 + 1 mod 12289) and the same for g against the
norm pass.  Moduli are not pooled.
usage: python3 supp_12289.py q seed   -> one JSON line;   python3 supp_12289.py summary file...  -> table"""
import sys, json, gzip
import numpy as np
from math import sqrt
from m1common import propose
from exp_gs import gs_ratio
N = 2048; P = 12289
def roots():
    for a in range(2, P):
        z = pow(a, (P - 1) // 4096, P)
        if pow(z, 2048, P) == P - 1: return [pow(z, 2 * k + 1, P) for k in range(N)]
if sys.argv[1] != "summary":
    q, seed = int(sys.argv[1]), int(sys.argv[2])
    stored = json.load(gzip.open(f"out/gs/gs_q{q}_{seed}.json.gz"))["records"]
    r = np.array(roots(), dtype=np.int64); V = np.ones((N, N), dtype=np.int64)
    for j in range(1, N): V[:, j] = V[:, j - 1] * r % P
    V = V.astype(np.float64)                       # entries < 2^14, |f_i| < 2^12: every dot product is exact in binary64
    rng = np.random.default_rng(seed); c = np.zeros((2, 2, 2), dtype=np.int64)
    for rec in stored:
        f, g = propose(rng, q); ok = gs_ratio(f, g, q) <= 1.0
        assert ok == bool(rec[0] & 1), "replay differs from the stored record"
        af = bool(np.any(np.mod(V @ np.array(f, dtype=np.float64), P) == 0))
        ag = bool(np.any(np.mod(V @ np.array(g, dtype=np.float64), P) == 0))
        if len(rec) > 2 and P in rec[2]["odd primes of gcd"]: assert af and ag
        c[int(ok), int(af), int(ag)] += 1
    print(json.dumps({"q": q, "seed": seed, "proposals": len(stored), "counts[pass][12289|n(f)][12289|n(g)]": c.tolist()}))
else:
    tot = {}
    for fn in sys.argv[2:]:
        for line in open(fn):
            d = json.loads(line); tot[d["q"]] = tot.get(d["q"], 0) + np.array(d["counts[pass][12289|n(f)][12289|n(g)]"])
    out = {}
    for q, c in sorted(tot.items()):
        n = int(c.sum()); res = {"proposals": n, "norm passes": int(c[1].sum())}
        for name, ev in (("12289 | n(f)", c.sum(axis=2)), ("12289 | n(g)", c.sum(axis=1)), ("12289 | n(f) and n(g)", np.stack([c[:, 0, 0] + c[:, 0, 1] + c[:, 1, 0], c[:, 1, 1]], axis=1))):
            a, b = int(ev[1, 1]), int(ev[1].sum()); e, m = int(ev[0, 1]), int(ev[0].sum())
            pe = (a + e) / n; pp = b / n; cov = a / n - pe * pp; se = sqrt(pe * (1 - pe) * pp * (1 - pp) / n)
            res[name] = {"P(event | pass)": a / b, "P(event | fail)": e / m, "P(event)": pe, "covariance": cov, "z": cov / se,
                         "pass, event": a, "fail, event": e}
        out[str(q)] = res
    print(json.dumps(out, indent=1))
