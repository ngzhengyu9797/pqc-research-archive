#!/usr/bin/env python3
"""M1 part B: what is PROVED about the residues of a vector of independent rounded Gaussians (the ideal pre-filter law).
X = rint(Y), Y ~ N(0, sigma^2), sigma = 1.17 sqrt(q/4096).  phi(theta) = E e(theta X).  Poisson summation:
   |phi(theta)| <= exp(-2 pi^2 sigma^2 theta^2) + 3 exp(-pi^2 sigma^2 / 2)          for |theta| <= 1/2.
p = 1 mod 4096, w_1..w_N the roots of x^N + 1 mod p.  For c in F_p^N \ 0 with support I,
   E e( sum_i c_i f(w_i) / p ) = prod_j phi(lam_j / p),   lam_j = sum_{i in I} c_i w_i^j   (centred representative),
so |.| <= exp(-2 pi^2 sigma^2 E(c)) + 2 N * 3 exp(-pi^2 sigma^2 / 2),   E(c) = sum_j (lam_j / p)^2.
 k = |I| = 1: E(c) depends only on the coset of c modulo the 4096th roots of unity: computed exactly for every coset.
 k >= 2: (lam_j, ..., lam_{j+k-1}), j = 0..N-1 (indices cyclic, lam_{j+N} = -lam_j) are N distinct nonzero points of Z^k
         (companion-matrix orbit, eigenvalues w_i^s != 1 for 0 < s < N), so  k * sum_j lam_j^2 >= m_k := the least sum of
         squared lengths of N distinct nonzero points of Z^k, i.e.  E(c) >= m_k / (k p^2).  [bound; exact min not computed]
Consequences printed: delta_k >= |P(f in P_i for all i in I) - p^-k|, and Bonferroni brackets for P(p | n(f)).
All logarithms are natural and rounded outward by hand (floor of exponents)."""
import json, itertools
from math import pi, sqrt, exp, log, comb, floor
N = 2048
def prim_root(p):
    fs = []; m = p - 1; d = 2
    while d * d <= m:
        if m % d == 0:
            fs.append(d)
            while m % d == 0: m //= d
        d += 1
    if m > 1: fs.append(m)
    for h in range(2, p):
        if all(pow(h, (p - 1) // f, p) != 1 for f in fs): return h
def E1(p):
    """min and max over cosets of sum_j ((c w^j mods p)/p)^2 (exact rational arithmetic in integers: returns sums of squares)"""
    h = prim_root(p); w = pow(h, (p - 1) // (2 * N), p); orb = [pow(w, j, p) for j in range(N)]
    lo = None; hi = 0
    for t in range((p - 1) // (2 * N)):
        c = pow(h, t, p); s = 0
        for o in orb:
            v = c * o % p; v = min(v, p - v); s += v * v
        lo = s if lo is None else min(lo, s); hi = max(hi, s)
    return lo, hi
def m_k(k):
    """least sum of |v|^2 over N distinct nonzero points of Z^k"""
    R = {2: 30, 3: 10, 4: 6}[k]; pts = sorted(sum(x * x for x in v) for v in itertools.product(range(-R, R + 1), repeat=k))[1:N + 1]
    assert pts[-1] < R * R                              # the box contains the whole ball used
    return sum(pts)
mk = {k: m_k(k) for k in (2, 3, 4)}
out = {"m_k": mk}
for q in (16760833, 8380417):
    s2 = 1.17 ** 2 * q / 4096; alias_ln = log(6 * N) - pi ** 2 * s2 / 2; res = {"sigma": sqrt(s2), "ln of aliasing term 6 N exp(-pi^2 sigma^2/2)": alias_ln}
    for p in (12289, 40961, 61441, 65537, q):
        lo, hi = E1(p); ln1 = -2 * pi ** 2 * s2 * lo / p ** 2
        r = {"cosets": (p - 1) // 4096, "k=1: min over cosets of sum_j lam_j^2": lo, "k=1: ln delta_1 <=": max(ln1, alias_ln) + log(2)}
        d = {1: exp(max(ln1, alias_ln) + log(2)) if max(ln1, alias_ln) > -700 else 0.0}
        for k in (2, 3, 4):
            lnk = -2 * pi ** 2 * s2 * mk[k] / (k * p * p); r["k=%d: ln delta_%d <=" % (k, k)] = max(lnk, alias_ln) + log(2)
            d[k] = min(1.0, exp(max(lnk, alias_ln) + log(2)))
        # Bonferroni with the proved joint bounds: S_k = C(N, k) p^-k up to C(N, k) max_{j<=k} delta_j
        S1 = N / p; e1 = N * d[1]; S2 = comb(N, 2) / p ** 2; e2 = comb(N, 2) * max(d[1], d[2])
        r["uniform value 1 - (1 - 1/p)^N"] = 1 - (1 - 1 / p) ** N
        r["proved: P(p | n(f)) <="] = S1 + e1
        r["proved: P(p | n(f)) >="] = S1 - e1 - S2 - e2 if e2 < 1 else None
        r["proved: P(p | n(f) and p | n(g)) in"] = [(S1 - e1 - S2 - e2) ** 2 if e2 < 1 else None, (S1 + e1) ** 2]
        res[p] = r
    out[q] = res
print(json.dumps(out, indent=1))
