#!/usr/bin/env python3
"""P4: every solver refusal ("gcd") of one seed of the P3 trial (p3_trial/p3_first_q16760833_<seed>.json), classified.
The generator stream default_rng(seed) is replayed; the replayed outcome of every proposal up to the last refusal is
asserted equal to the archived log (norm / f, g not invertible / gcd).  For each refused (f, g):
  (A) impossible mod 2:  x^N + 1 = (x + 1)^N mod 2, so P = (2, x + 1) is the only prime above 2 and f in P iff f(1) is
      even.  If f(1) and g(1) are both even then f G - g F lies in P for all F, G, and q is odd: no solution.
  (B) solvable:  for a in (1, -1): h = f + a g; if the P2 solver returns (U, G) for (h, g), h G - g U = q, put
      F = U - a G, so f G - g F = h G - g U = q; then one exact reduction step of (F, G) against the ORIGINAL (f, g).
      Checked: equation in exact integers, final projection residual in [-1/2, 1/2); then setup (n2048_p3.classify).
A refusal that is neither (A) nor solved by (B) is reported as 'unresolved'.  The solver itself is NOT changed: these
inputs remain refused by the P3/P4 generator; this script only measures what the solver predicate excludes.
usage: FALCON_PY=... Q2048=16760833 KEYDIR2048=dir python3 p4_refusals.py seed"""
import sys, os, json, pickle, time
a_ = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p3 as p3, n2048_p2, n2048
import numpy as np
from n2048 import eb, ntrugen
from math import sqrt, gcd
seed = int(a_[1]); N, Q = eb.N, eb.Q; here = os.path.dirname(os.path.abspath(__file__))
arch = json.load(open(os.path.join(here, "p3_trial", "p3_first_q%d_%d.json" % (Q, seed)))); alog = arch["proposal reasons, in order"]
last = max(i for i, r in enumerate(alog) if r == "gcd"); rng = np.random.default_rng(seed); sig = 1.17 * sqrt(Q / (2 * N)); out = []
def absnorm(f):
    while len(f) > 1: f = ntrugen.field_norm(f)
    return f[0]
for idx in range(last + 1):
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
    if ntrugen.gs_norm(f, g, Q) > (1.17 ** 2) * Q: r = "norm"
    elif not eb.invertible(f): r = "f not invertible"
    elif not eb.invertible(g): r = "g not invertible"
    else:
        assert alog[idx] == "gcd", (idx, alog[idx])                    # an 'ok' can only be the last entry, beyond `last`
        try: ntrugen.ntru_solve(f, g); r = "ok"
        except ValueError: r = "gcd"
    assert r == alog[idx], (idx, r, alog[idx])
    if r != "gcd": continue
    d = gcd(absnorm(f), absnorm(g)); rec = {"seed": seed, "proposal (1-based)": idx + 1, "f(1), g(1) parity": [sum(f) % 2, sum(g) % 2],
                                           "gcd(N(f), N(g)): even, bits": [d % 2 == 0, d.bit_length()]}
    od = d
    while od % 2 == 0: od //= 2
    rec["odd part of the gcd"] = od if od < 10 ** 30 else "%d bits" % od.bit_length()
    if sum(f) % 2 == 0 and sum(g) % 2 == 0: rec["class"] = "impossible mod 2"; assert d % 2 == 0; out.append(rec); continue
    assert d % 2 == 1 and d > 1; rec["class"] = "unresolved"
    for a in (1, -1):
        h = [x + a * y for x, y in zip(f, g)]
        try: U, G = ntrugen.ntru_solve(h, g)
        except ValueError: rec.setdefault("a refused", []).append(a); continue
        F = [int(u) - a * int(v) for u, v in zip(U, G)]; G = [int(v) for v in G]
        F, G = n2048.reduce_exact(f, g, F, G); F = [int(c) for c in F]; G = [int(c) for c in G]
        eq = [x - y for x, y in zip(n2048.karamul(f, G), n2048.karamul(g, F))] == [Q] + [0] * (N - 1)
        num, det = n2048.projection(f, g, F, G); res_ok = all(-det <= 2 * x < det for x in num)
        hk = [int(x) for x in eb.negmul(g, eb.polyinv(f))]
        pickle.dump((f, g, F, G, hk, idx + 1), open(os.path.join(os.environ["KEYDIR"], "refused_%d_%d.pickle" % (seed, idx + 1)), "wb"))
        t = time.perf_counter(); st, srec = p3.classify((f, g, F, G), seed); srec["setup_s"] = time.perf_counter() - t
        rec.update({"class": "solvable", "a": a, "f G - g F == q (exact integers)": eq, "final residual in [-1/2, 1/2)": res_ok,
                    "max |F|, |G|": [max(map(abs, F)), max(map(abs, G))], "setup": srec}); break
    out.append(rec)
json.dump(out, open(os.path.join(here, "p4_refusals", "p4_refusals_q%d_%d.json" % (Q, seed)), "w"), indent=1, default=str)
print(json.dumps([{k: v for k, v in r.items() if k != "setup"} | ({"setup class": r["setup"]["class"], "C3": r["setup"].get("cert", {}).get("centre_bound_log2")} if "setup" in r else {}) for r in out], default=str))
