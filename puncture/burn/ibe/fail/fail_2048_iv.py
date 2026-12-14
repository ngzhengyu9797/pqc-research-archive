#!/usr/bin/env python3
"""N = 2048, P3: four-slot (and one-slot) forward failure bounds with shared sender coins, in interval arithmetic,
from the EXACT law of V = |r|^2 + |e1|^2:  P(V = v) = [z^v] (3 + 4 z + z^4)^4096 / 8^4096  (integer coefficients, exact;
their sum is asserted to equal 8^4096).  Independent of fail_2048_k.py (binary64) except for the thresholds
fail_2048.checks (integers) and the definitions.  Upper endpoints only are reported.

Bound: P(all k slots fail) <= sum_v P(V = v) min(1, g(v))^k, Gaussian comparison lemma of IBE_BURN.md 4c(b), n = 2N:
  g(v) = C e^J sqrt(s2 v) / (T' sqrt(2 pi)) exp(-T'^2 / (2 s2 v)),  J = 2N / (24 sigma^2),  T' = T - |a|_1 / 2,
  rep 1: a = w, s2 = sigma^2, C = 512;   rep 2: a = w +- J w, |a|_2^2 = 2 v, s2 = 2 sigma^2, C = 1024.
|a|_1 (corrected in P3, Astra 6.3): J maps each coefficient pair (x, y) = (w_i, w_(i+N/2)) of a block to (-y, x), so
  the two coordinates of w +- J w on that pair are x -+ y and y +- x, and |x + y| + |x - y| = 2 max(|x|, |y|) <= 4.
  With N pairs: |w +- J w|_1 <= 4N (not 8N as in P2), and also <= 2 sum (x^2 + y^2) = 2 v (integers).
  worst case:   |a|_1 <= 4N for rep 1 and rep 2.
  V-dependent:  rep 1 |a|_1 <= min(v, sqrt(2N v), 4N);  rep 2 |a|_1 <= min(2 v, sqrt(2N * 2 v), 4N).
Chernoff: g(v) = C exp(-T^2 / (2 s2 v)) (optimal lambda for each v).
Transfer: (B_k R^k)^(512/513), ln R per extraction <= the binary64 value in pilot_budget.json, taken as a premise.
sigma = eta * 1.17 * sqrt(q) with eta = 1.298280334344292 as a decimal, enclosed."""
import json, os, sys
from math import comb
from mpmath import iv, mp
import fail_2048 as f
iv.prec = 160; N = 2048; n = 2 * N; A = 513; I = iv.mpf
here = os.path.dirname(os.path.abspath(__file__)); bud = json.load(open(os.path.join(here, "..", "extract", "pilot_budget.json")))
def lawV():
    # [z^v] (3 + 4 z + z^4)^n = sum_c C(n, c) C(n - c, b) 3^(n - b - c) 4^b, b = v - 4 c
    P = [0] * (4 * n + 1); p3 = [3 ** i for i in range(n + 1)]
    for c in range(n + 1):
        cc = comb(n, c); m = n - c; t = cc * p3[m]                    # b = 0 term: C(n,c) 3^(n-c)
        for b in range(m + 1):
            P[b + 4 * c] += t
            if b < m: t = t * 4 * (m - b) // (3 * (b + 1))             # exact: t = C(n,c) C(m,b) 3^(m-b) 4^b
    assert sum(P) == 8 ** n and all(x > 0 for x in P[:2]) and P[4 * n] == 1
    return P
def row(Q, du, dv, rep, tag, P):
    Dv, B1, need2 = f.checks(Q, du, dv); T = B1 - 2 - Dv if rep == 1 else need2 - 2 * (2 + Dv); C = 512 * rep
    sig = I("1.298280334344292") * I("1.17") * iv.sqrt(Q); s2 = sig * sig * rep; J = I(n) / (24 * sig * sig); tot = I(8) ** n
    lr = I(repr(bud["q = %d" % Q]["ln R_513 per extraction"])); ln2 = iv.log(2); out = {"config": tag, "q": Q, "rep": rep, "T": T}
    lg = {"Chernoff": [], "Gaussian tail, worst-case shift 2N": [], "Gaussian tail, V-dependent shift": []}
    for v in range(1, 4 * n + 1):
        sv = s2 * v
        lg["Chernoff"].append(iv.log(C) - I(T) ** 2 / (2 * sv))
        for name, l1 in (("Gaussian tail, worst-case shift 2N", I(2 * n)),
                         ("Gaussian tail, V-dependent shift", min(I(v) * rep, iv.sqrt(I(n) * v * rep), I(2 * n), key=lambda x: x.b))):
            Tp = T - l1 / 2; assert Tp.a > 0
            lg[name].append(iv.log(C) + J + iv.log(sv) / 2 - iv.log(Tp * iv.sqrt(2 * iv.pi)) - Tp ** 2 / (2 * sv))
    for name, L in lg.items():
        for k in (1, 4):
            s = I(P[0])                                                  # v = 0: bound 1
            for v in range(1, 4 * n + 1):
                x = L[v - 1]; s += P[v] * (iv.exp(k * x) if x.b < 0 else I(1))
            fw = iv.log(s / tot) / ln2; tr = (fw + k * lr / ln2) * (A - 1) / A
            out["%s, k=%d: log2 forward / transferred (upper endpoints)" % (name, k)] = [float(mp.mpf(fw.b)) + 1e-9, float(mp.mpf(tr.b)) + 1e-9]
    return out
if __name__ == "__main__":
    E = range(-2, 3); assert all(abs(x + y) + abs(x - y) == 2 * max(abs(x), abs(y)) <= 4 for x in E for y in E)     # pair identity, all 25 pairs
    assert all(abs(x + y) + abs(x - y) <= 2 * (x * x + y * y) for x in E for y in E)                                # <= 2 v contribution (integers)
    P = lawV(); res = {"pair identity |x+y| + |x-y| = 2 max(|x|,|y|) <= 4 on all 25 pairs": True, "sum of coefficients == 8^4096": True, "precision bits": iv.prec,
                       "rows": [row(16760833, 24, 3, 1, "1", P), row(16760833, 24, 4, 1, "2", P), row(8380417, 23, 3, 2, "3", P)]}
    json.dump(res, open(os.path.join(here, "fail_2048_iv.json"), "w"), indent=1); print(json.dumps(res, indent=1))
