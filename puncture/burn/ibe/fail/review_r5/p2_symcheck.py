#!/usr/bin/env python3
"""Check of the reduction used in p1_bounds2.rep4 (two quadratic forms instead of 16 sign patterns):
(i) every form ||E_eps rho||^2 on Z^4 equals 4*cyc(+) after a signed permutation of the coordinates;
(ii) the family of laws of e + delta_u(t + e) of row C is closed under negation (needed for (i) to transfer)."""
import numpy as np, itertools
from math import comb
Q = 8380417
def form(eps):
    M = np.zeros((4, 4))
    for i in range(4):
        for t in range(4):
            j = i + t; M[i, j % 4] += eps[t] * (1 if j < 4 else -1)
    return M.T @ M
G = np.eye(4)
for i, j, c in ((0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 0, -1)): G[i, j] += c / 2; G[j, i] += c / 2
ok = True
for eps in itertools.product((1, -1), repeat=4):
    F = form(eps); hit = False
    for p in itertools.permutations(range(4)):
        for sg in itertools.product((1, -1), repeat=4):
            P = np.zeros((4, 4))
            for i in range(4): P[i, p[i]] = sg[i]
            if np.allclose(P.T @ (4 * G) @ P, F): hit = True; break
        if hit: break
    ok &= hit
print("(i) all 16 forms are signed permutations of 4*cyc(+):", ok)
ya = np.arange(Q, dtype=np.int64)
def cen(x): x = x % Q; return np.where(x > Q // 2, x - Q, x)
for name, eta, du, rule in (("C", 4, 21, "nearest"), ("C-low", 4, 21, "low")):
    c = ((ya << du) + Q // 2) // Q % (1 << du)
    u = ((c * Q + (1 << (du - 1))) >> du) % Q if rule == "nearest" else (-((-(2 * c - 1) * Q) >> (du + 1))) % Q
    dl = cen(u - ya); vals = list(range(-eta, eta + 1)); pr = [comb(2 * eta, k) / 4 ** eta for k in range(2 * eta + 1)]
    pats = np.unique(np.stack([e + dl[(ya + e) % Q] for e in vals], 1), axis=0)
    def law(p, sign):
        d = {}
        for x, w in zip(p, pr): d[sign * int(x)] = d.get(sign * int(x), 0) + w
        return tuple(sorted(d.items()))
    S = {law(p, 1) for p in pats}; Sm = {law(p, -1) for p in pats}
    print("(ii)", name, "laws:", len(pats), "distinct as laws:", len(S), "closed under negation:", S == Sm)
