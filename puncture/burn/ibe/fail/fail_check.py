#!/usr/bin/env python3
"""Checks of the algebra behind fail_bound.py on real E-1/C-1 keys (seed 101): for honest encryptions in each row,
(1) the decoder input equals m (q+1)/2 + X + e2 + delta_v mod q with X = coefficient of r s1 - (e1 + delta_u) s2 over
the integers, exactly; (2) the decoder (benchmark rule for rep 1; the rule of 4b for rep 4) returns m; (3) the observed
|X| against T.  Finite test on one key; it does not test the tail."""
import sys, os, json; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "extract"))
import numpy as np, extract_e1 as e1, ref_compare as rc, fail_bound as fb
Q, N, M = fb.Q, fb.N, fb.M
key = rc.getkey(101); h = key[4]; st = e1.setup(key[:4]); rng = np.random.default_rng(7)
def cen(x): x = np.asarray(x) % Q; return np.where(x > Q // 2, x - Q, x)
def draw(name, n):
    if name == "tern": return rng.integers(-1, 2, n)
    eta = {"cbd2": 2, "cbd4": 4}[name]; return rng.integers(0, 2, (eta, n)).sum(0) - rng.integers(0, 2, (eta, n)).sum(0)
out = {}; ids = 12; keys = [(rc.hid(i),) + tuple(e1.extract(st, rc.hid(i))) for i in range(ids)]
for tag, name, du, dv, rep in (("A", "cbd2", 23, 4, 1), ("B", "tern", 22, 4, 1), ("C", "cbd4", 21, 3, 4)):
    worst = 0; errs = 0; ident = True; sumabs = 0; sq = 0.0; cnt = 0
    for c, s1, s2 in keys:
        for _ in range(4):
            L = 256 * rep; r, ee, e2 = draw(name, N), draw(name, N), draw(name, L); m = rng.integers(0, 2, 256); enc = np.tile(m, rep)     # bit b at b + 256 t
            y = (rc.negmul(r, h) + ee) % Q; u = fb.decomp(fb.comp(y, du), du); du_ = cen(u - y)
            v0 = (rc.negmul(r, c)[:L] + e2 + enc * M) % Q; v = fb.decomp(fb.comp(v0, dv), dv); dv_ = cen(v - v0)
            w = (v - rc.negmul(s2, u % Q)[:L]) % Q
            X = np.array(e1.rmul([int(x) for x in r], s1), dtype=object) - np.array(e1.rmul([int(x) for x in ee + du_], s2), dtype=object)
            X = np.array([int(x) for x in X[:L]], dtype=np.int64)
            ident &= bool(((w - (enc * M + X + e2 + dv_)) % Q == 0).all())
            if rep == 1: dec = ((w + Q // 4) % Q) // M; worst = max(worst, int(np.abs(X).max()))
            else:
                yv = np.minimum(w, Q - w).reshape(rep, 256).sum(0); dec = (yv >= Q - 1).astype(int); worst = max(worst, int(np.abs(X).reshape(rep, 256).sum(0).max()))
            errs += int((dec != m).sum()); sq += float((X.astype(np.float64) ** 2).sum()); cnt += L
    out[tag] = {"encryptions": ids * 4, "identity holds": ident, "bit errors": errs, "largest |X| (rep 1) or sum of 4 |X| (rep 4)": worst, "rms of X": (sq / cnt) ** .5}
print(json.dumps(out, indent=1)); json.dump(out, open("fail_check_seed101.json", "w"), indent=1)
