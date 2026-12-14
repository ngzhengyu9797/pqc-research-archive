#!/usr/bin/env python3
"""Post-freeze audit of math-note.md section 3.1 (the determinant/rank bound), numerically, at the real size.
For a character supported on k prime ideals above a split p (N = 2048), the pulled-back frequency is z/p with
z_j = sum_i c_i w_i^j mod p.  Claim audited:  rank of (multiplication by z) mod p <= k, so p^(N-k) | n(z') for every
integer lift z' of z, hence ||z'||_2 >= p^(1 - k/N).  Checks, for random supports and coefficients:
  (a) rank mod p of the negacyclic multiplication matrix of z equals k  (via deg gcd(z, x^N + 1) = N - k in F_p[x]);
  (b) v_p(n(z_centred)) >= N - k  (exact integer norm);
  (c) sum_j (z_j/p)^2 for the centred lift against the bound p^(-2k/N), and against the frozen k = 1, 2 bounds.
usage: python3 audit_fourier.py"""
import json, random
from flint import nmod_poly
from m1common import absnorm
N = 2048
def roots(p):
    for h in range(2, p):
        w = pow(h, (p - 1) // (2 * N), p)
        if pow(w, N, p) == p - 1: return [pow(w, 2 * i + 1, p) for i in range(N)]
def vp(x, p):
    v = 0
    while x and x % p == 0: x //= p; v += 1
    return v
random.seed(20261214); out = []
for p in (12289, 40961, 16760833):
    W = roots(p); pows = None
    for k in (1, 2, 3, 8, 32):
        worst = None; ok_rank = ok_val = 0; trials = 6
        for _ in range(trials):
            I = random.sample(range(N), k); c = [random.randrange(1, p) for _ in I]
            z = [0] * N
            for ci, i in zip(c, I):
                w = W[i]; t = ci
                for j in range(N):
                    z[j] = (z[j] + t) % p; t = t * w % p
            zc = [v - p if v > p // 2 else v for v in z]
            g = nmod_poly([1] + [0] * (N - 1) + [1], p).gcd(nmod_poly(z, p))
            ok_rank += (N - g.degree()) == k
            ok_val += vp(absnorm(zc), p) >= N - k
            e = sum(v * v for v in zc) / p ** 2; worst = e if worst is None else min(worst, e)
        out.append({"p": p, "k": k, "trials": trials, "rank mod p = k": ok_rank, "v_p(n(z)) >= N - k": ok_val,
                    "min sum (z_j/p)^2 seen": worst, "bound p^(-2k/N)": p ** (-2 * k / N)})
print(json.dumps(out, indent=1))
