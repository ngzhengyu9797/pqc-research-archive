#!/usr/bin/env python3
"""Part 2: reviewer's own evaluation of the formulas stated in IBE_BURN.md 4b(c), 4c(b) (Chernoff and Mills variants,
worst residue per coordinate, k = 1 and 4, rep = 1 and rep = 4), written without importing the repository code.
Output: p2_compare.json, compared against the rerun fail_bound.json / fail_mills.json by p2_diff.py."""
import numpy as np, json, itertools, sys
from math import log, sqrt, pi, e as EU
from scipy.optimize import minimize_scalar
Q, N = 8380417, 1024
SIGMA = 1.298280334344292 * 1.17 * sqrt(Q)
LNR1 = 2048 * 4.757092411243042e-12 + 1.455198e-11
AL = 512 / 513
def comp(x, d): return ((x << d) + Q // 2) // Q % (1 << d)
def dnear(y, d): return ((y * Q + (1 << (d - 1))) >> d) % Q
def dlow(y, d): return (-((-(2 * y - 1) * Q) >> (d + 1))) % Q
def cen(x): x = x % Q; return np.where(x > Q // 2, x - Q, x)
ya = np.arange(Q, dtype=np.int64)
def chi(name):
    if name == "tern": return {-1: 1/3, 0: 1/3, 1: 1/3}
    eta = 2 if name == "cbd2" else 4
    from math import comb
    return {k - eta: comb(2 * eta, k) / 4 ** eta for k in range(2 * eta + 1)}
def laws(c, du, rule):
    """distinct laws of e + delta_u(t + e), as rows of values aligned with sorted support of chi"""
    vals = sorted(c)
    if du >= 23: return np.array([vals])
    dl = cen((dnear if rule == "nearest" else dlow)(comp(ya, du), du) - ya)
    return np.unique(np.stack([e + dl[(ya + e) % Q] for e in vals], 1), axis=0)
def dvmax(dv): return int(np.abs(cen(dnear(comp(ya, dv), dv) - ya)).max())
def opt(f, lo, hi):
    r = minimize_scalar(f, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12}); return float(r.fun)
def tr(v, k): return AL * (v + k * LNR1 / log(2))

def rep1(c, du, dv, rule):
    vals = sorted(c); pr = np.array([c[e] for e in vals]); L = laws(c, du, rule).astype(float); emax = max(c); wmax = int(np.abs(L).max())
    T = (Q // 4 - 1) - emax - dvmax(dv)            # wrong bit => |X| >= T + 1 > T
    def lnM(a): return N * (log((pr * np.exp(a * np.array(vals, float) ** 2)).sum()) + log((np.exp(a * L ** 2) * pr).sum(1).max()))
    Tp = T - N * (emax + wmax) / 2; jen = 2 * N / (24 * SIGMA ** 2); out = {"T": T}
    for k in (1, 4):
        ch = opt(lambda l: (k * log(512) - k * l * T + lnM(k * (SIGMA * l) ** 2 / 2)) / log(2), 1e-7, 2e-4)
        pre = k * (log(512) + jen + log(SIGMA / (Tp * sqrt(2 * pi))))
        def mills(l, b): return (pre - k / 2 * log(2 * EU * b / k) - k * l * Tp + lnM(k * (SIGMA * l) ** 2 / 2 + b)) / log(2)
        ml = min(opt(lambda l: mills(l, b), 1e-7, 2e-4) for b in np.geomspace(1e-6, 1e-2, 80))
        out[k] = {"chernoff": [ch, tr(ch, k)], "mills": [ml, tr(ml, k)]}
    return out

def rep4(c, du, dv, rule):
    vals = sorted(c); pr = np.array([c[e] for e in vals]); Lw = laws(c, du, rule); emax = max(c); W = int(np.abs(Lw).max())
    T = Q - 1 - 4 * (emax + dvmax(dv)); g = np.arange(-W, W + 1)
    PI = np.zeros((len(Lw), 2 * W + 1)); PR = np.zeros(2 * W + 1)
    for i, row in enumerate(Lw):
        for x, w in zip(row, pr): PI[i, x + W] += w
    for x, w in zip(vals, pr): PR[x + W] += w
    # ||E rho||^2 in Z[y]/(y^4+1), E = sum_t eps_t y^{-t}: explicit negacyclic product, own indexing
    def norm2(eps):
        A, B, C, D = np.meshgrid(g, g, g, g, indexing="ij"); co = [A, B, C, D]; tot = 0
        for i in range(4):                               # coefficient i of sum_t eps_t y^{-t} rho
            s = 0
            for t in range(4):
                j = i + t                                # y^{-t} y^{j} = y^{i}
                s = s + eps[t] * (co[j] if j < 4 else -co[j - 4])
            tot = tot + s * s
        return tot.astype(float)
    pats = [(1,) + s for s in itertools.product((1, -1), repeat=3)]; nq = [norm2(e) for e in pats]
    def lnM(a):
        best = -1e300
        for q_ in nq:
            K = np.exp(a * q_); mr = np.einsum("abcd,a,b,c,d->", K, PR, PR, PR, PR)
            X = np.tensordot(PI, K, axes=(1, 0)); X = np.tensordot(PI, X, axes=(1, 1)); X = np.tensordot(PI, X, axes=(1, 2)); X = np.tensordot(PI, X, axes=(1, 3))
            best = max(best, log(mr) + log(X.max()))
        return (N // 4) * best
    Tp = T - 4 * N * (emax + W) / 2; jen = 2 * N / (24 * SIGMA ** 2); out = {"T": T, "laws": len(Lw)}
    for k in (1, 4):
        ch = opt(lambda l: (k * log(4096) - k * l * T + lnM(k * (SIGMA * l) ** 2 / 2)) / log(2), 1e-7, 6e-5)
        pre = k * (log(4096) + jen + log(SIGMA / (Tp * sqrt(2 * pi))))
        def mills(l, b): return (pre - k / 2 * log(2 * EU * b / k) - k * l * Tp + lnM(k * (SIGMA * l) ** 2 / 2 + b)) / log(2)
        ml = min(opt(lambda l: mills(l, b), 1e-7, 6e-5) for b in np.geomspace(3e-6, 3e-4, 8))
        out[k] = {"chernoff": [ch, tr(ch, k)], "mills": [ml, tr(ml, k)]}
    return out

ROWS = (("A", "cbd2", 1, 23, 4, "nearest"), ("B", "tern", 1, 22, 4, "nearest"), ("B-low", "tern", 1, 22, 4, "low"), ("D-nearest", "cbd2", 1, 22, 4, "nearest"),
        ("D", "cbd2", 1, 22, 4, "low"), ("E", "cbd2", 1, 23, 3, "nearest"), ("F", "tern", 1, 22, 3, "low"), ("F-nearest", "tern", 1, 22, 3, "nearest"),
        ("G", "cbd2", 1, 22, 3, "low"), ("C", "cbd4", 4, 21, 3, "nearest"), ("C-low", "cbd4", 4, 21, 3, "low"))
res = {}
for tag, name, rep, du, dv, rule in ROWS:
    if len(sys.argv) > 1 and tag not in sys.argv[1:]: continue
    res[tag] = (rep1 if rep == 1 else rep4)(chi(name), du, dv, rule); print(tag, json.dumps(res[tag]), flush=True)
    json.dump(res, open("p2_compare.json", "w"), indent=1)
