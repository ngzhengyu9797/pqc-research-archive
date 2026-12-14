#!/usr/bin/env python3
"""P3: a constructed input on which the NTRU equation f G - g F = q is solvable but the P2 solver refuses.
The P2 solver (falcon.py ntru_solve) descends to degree 1 and requires gcd(N(f), N(g)) = 1 for the absolute norms.
That is sufficient, not necessary: (f, g) = R only needs f, g to share no prime IDEAL.  Construction: 5 R = P1 P2 with
P1 = (5, x^1024 - 2), P2 = (5, x^1024 + 2) (x^2048 + 1 = (x^1024 - 2)(x^1024 + 2) mod 5).  Draw f, g from the proposal
law (default_rng([seed, 5])), then move each coefficient f_i, g_i (i < 1024) by an integer in {-2..2} so that
f in P1 (f_i + 2 f_(i+1024) = 0 mod 5) and g in P2 (g_i - 2 g_(i+1024) = 0 mod 5).  Then 5 | N(f), 5 | N(g).
Solution: same tower, stopped at degree 2 (Z[i]), where u f' + v g' = unit is found by the Euclidean algorithm in Z[i];
lifting and reduction are the P2 exact steps.  NOT a draw of the proposal law; a constructed input.
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p3_solvable.py seed"""
import sys, os, json, pickle
a = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p2, n2048
import numpy as np
import extract_e1 as e1
from n2048 import eb, ntrugen
from math import sqrt, gcd
seed = int(a[1]); N, Q = eb.N, eb.Q; H = N // 2
gm = lambda a, b: (a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0])
def gdiv(a, b):
    n = b[0] * b[0] + b[1] * b[1]; x = a[0] * b[0] + a[1] * b[1]; y = a[1] * b[0] - a[0] * b[1]
    return ((2 * x + n) // (2 * n), (2 * y + n) // (2 * n))
def gxgcd(a, b):
    x0, x1, y0, y1 = (1, 0), (0, 0), (0, 0), (1, 0)
    while b != (0, 0):
        k = gdiv(a, b); kb = gm(k, b); a, b = b, (a[0] - kb[0], a[1] - kb[1])
        kx = gm(k, x1); x0, x1 = x1, (x0[0] - kx[0], x0[1] - kx[1]); ky = gm(k, y1); y0, y1 = y1, (y0[0] - ky[0], y0[1] - ky[1])
    return a, x0, y0
def solve2(f, g):
    n = len(f)
    if n == 2:
        d, u, v = gxgcd(tuple(f), tuple(g))
        if d[0] * d[0] + d[1] * d[1] != 1: raise ValueError("no solution: (f, g) != R at degree 2")
        di = (d[0], -d[1]); u = gm(u, di); v = gm(v, di)               # u f + v g = 1
        return [-Q * v[0], -Q * v[1]], [Q * u[0], Q * u[1]]
    Fp, Gp = solve2(ntrugen.field_norm(f), ntrugen.field_norm(g))
    F = ntrugen.karamul(ntrugen.lift(Fp), ntrugen.galois_conjugate(g)); G = ntrugen.karamul(ntrugen.lift(Gp), ntrugen.galois_conjugate(f))
    return ntrugen.reduce(f, g, F, G)
def absnorm(f):
    while len(f) > 1: f = ntrugen.field_norm(f)
    return f[0]
rng = np.random.default_rng([seed, 5]); sig = 1.17 * sqrt(Q / (2 * N)); log = []
kp = os.path.join(os.environ["KEYDIR"], "solvable_%d.pickle" % seed)
while True:
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
    for i in range(H):
        r = (f[i] + 2 * f[i + H]) % 5; f[i] -= r if r <= 2 else r - 5
        r = (g[i] - 2 * g[i + H]) % 5; g[i] -= r if r <= 2 else r - 5
    if ntrugen.gs_norm(f, g, Q) > (1.17 ** 2) * Q: log.append("norm"); continue
    if not eb.invertible(f): log.append("f not invertible"); continue
    if not eb.invertible(g): log.append("g not invertible"); continue
    log.append("passes norm and both invertibility tests"); break
nf, ng = absnorm(f), absnorm(g); res = {"seed": seed, "q": Q, "proposals": log, "gcd(N(f), N(g))": gcd(nf, ng), "N(f) mod q != 0": nf % Q != 0}
try: ntrugen.ntru_solve(f, g); res["P2 solver"] = "returned"
except ValueError: res["P2 solver"] = "refused (ValueError at degree 1: gcd != 1), logged as 'gcd'"
if os.path.exists(kp): F, G = pickle.load(open(kp, "rb"))[2:]
else:
    F, G = solve2(f, g); F = [int(c) for c in F]; G = [int(c) for c in G]; pickle.dump((f, g, F, G), open(kp, "wb"))
z = [x - y for x, y in zip(n2048.karamul(f, G), n2048.karamul(g, F))]; res["f G - g F == q (exact integers)"] = z == [Q] + [0] * (N - 1)
num, det = n2048.projection(f, g, F, G); res["final residual in [-1/2, 1/2)"] = all(-det <= 2 * x < det for x in num)
res["max |F|, |G|"] = [max(map(abs, F)), max(map(abs, G))]
try: st = e1.setup((f, g, F, G), seed); res["setup"] = {"returned": True, "cert": st["cert"]}
except Exception as e: res["setup"] = {"returned": False, "exception": type(e).__name__, "message": str(e)[:300]}
print(json.dumps(res, indent=1, default=str))
