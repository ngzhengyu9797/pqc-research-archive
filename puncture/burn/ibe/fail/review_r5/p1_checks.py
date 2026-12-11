#!/usr/bin/env python3
"""Checks of the Part 1 derivation (identities and thresholds), independent of the repository's fail/ scripts."""
import numpy as np, itertools
from math import sqrt, erfc, pi, exp
from p1_bounds import Q, N, SIGMA, comp, dec_near, dec_low, centred, delta_table, chi_pmf
rng = np.random.default_rng(2026)

def negmul(a, b):
    """negacyclic product mod Q with exact integers (Kronecker substitution)."""
    a = [int(x) % Q for x in a]; b = [int(x) % Q for x in b]
    S = 64; A = sum(x << (S * i) for i, x in enumerate(a)); B = sum(x << (S * i) for i, x in enumerate(b))
    C = A * B; mask = (1 << S) - 1
    c = [(C >> (S * i)) & mask for i in range(2 * len(a) - 1)] + [0]
    n = len(a)
    return np.array([(c[i] - c[i + n]) % Q for i in range(n)], dtype=np.int64)

# 1. rep = 1 decoder: exhaustive over the centred noise n, both message bits
half = (Q + 1) // 2
n = np.arange(-(Q - 1) // 2, (Q - 1) // 2 + 1, dtype=np.int64)
for m in (0, 1):
    w = (m * half + n) % Q
    bit = ((w + Q // 4) % Q) // half
    bad = n[bit != m]
    print(f"rep1 m={m}: wrong iff n <= {bad[bad < 0].max()} or n >= {bad[bad > 0].min()}; min |n| wrong = {np.abs(bad).min()}  (floor(q/4) = {Q//4})")
    assert np.abs(bad).min() == Q // 4 + (1 - m)

# 2. rep = 4 decoder: wrong iff sum|n_t| >= q + #neg (m=1), >= q-1 (m=0); random + boundary tests
def dec4(w): y = np.minimum(w, Q - w); return int(y.sum() >= Q - 1)
cnt = 0
for trial in range(400000):
    m = trial & 1
    if trial % 4 < 2:
        nn = rng.integers(-(Q - 1) // 2, (Q - 1) // 2 + 1, 4)
    else:   # near the boundary
        nn = rng.integers(-(Q - 1) // 2, (Q - 1) // 2 + 1, 4); tgt = Q - 1 + rng.integers(-3, 6)
        s = np.abs(nn[:3]).sum(); last = tgt - s
        if abs(last) > (Q - 1) // 2: continue
        nn[3] = last * rng.choice([-1, 1])
    w = (m * half + nn) % Q
    wrong = dec4(w) != m
    pred = (np.abs(nn).sum() >= Q - 1) if m == 0 else (np.abs(nn).sum() >= Q + int((nn < 0).sum()))
    assert wrong == pred, (m, nn); cnt += 1
print("rep4 decoder rule verified on", cnt, "cases: m=0 wrong iff sum|n| >= q-1 ; m=1 wrong iff sum|n| >= q + #negative")

# 3. compression error ranges and preimage sizes
for d, mode in ((23, "nearest"), (22, "nearest"), (22, "low"), (21, "nearest"), (21, "low"), (4, "nearest"), (3, "nearest")):
    dl = delta_table(d, mode); pre = np.bincount(comp(np.arange(Q), d), minlength=1 << d)
    print(f"d={d:2d} {mode:8s} delta in [{dl.min()}, {dl.max()}]  preimage sizes {sorted(set(pre.tolist()))}  ceil(q/2^d)={-(-Q >> d)}")

# 4. noise identity on full-size instances under the forward law (h uniform; any h works)
def draw(chiname, n):
    if chiname == "ternary": return rng.integers(-1, 2, n)
    eta = int(chiname[3:]); return rng.integers(0, 2, (eta, n)).sum(0) - rng.integers(0, 2, (eta, n)).sum(0)
for chiname, rep, du, dv, mode in (("cbd2", 1, 23, 4, "nearest"), ("ternary", 1, 22, 4, "low"), ("cbd4", 4, 21, 3, "nearest")):
    h = rng.integers(0, Q, N)
    s1 = np.rint(rng.normal(0, SIGMA, N)).astype(np.int64); s2 = np.rint(rng.normal(0, SIGMA, N)).astype(np.int64)
    c = (s1 + negmul(s2, h)) % Q
    r, e1, e2 = draw(chiname, N), draw(chiname, N), draw(chiname, 256 * rep); m = rng.integers(0, 2, 256)
    enc = np.tile(m, rep) * half
    x = (negmul(r, h) + e1) % Q; u = comp(x, du)
    ud = dec_near(u, du) if mode == "nearest" else dec_low(u, du)
    du_err = centred(ud - x); eps = e1 + du_err
    pv = (negmul(r, c)[:256 * rep] + e2 + enc) % Q; v = comp(pv, dv); dv_err = centred(dec_near(v, dv) - pv)
    w = (dec_near(v, dv) - negmul(ud, s2)[:256 * rep]) % Q
    # integer noise, no reduction
    def negconv_int(a, b):
        full = np.convolve(a.astype(object), b.astype(object)); full = np.concatenate([full, [0]])
        return full[:N] - full[N:]
    X = (negconv_int(r, s1) - negconv_int(eps, s2))[:256 * rep]
    noise = X + e2 + dv_err
    assert all((int(w[i]) - int(enc[i]) - int(noise[i])) % Q == 0 for i in range(256 * rep))
    # variance of X_p given (r, eps) and autocorrelation identity
    rows = lambda p: np.concatenate([[(1 if p - k >= 0 else -1) * r[(p - k) % N] for k in range(N)],
                                     [-(1 if p - k >= 0 else -1) * eps[(p - k) % N] for k in range(N)]])
    s = np.concatenate([s1, s2])
    assert all(int(rows(p) @ s) == int(X[p]) for p in (0, 5, 255))
    W = int((r * r).sum() + (eps * eps).sum())
    def A(z, lag): return int(negconv_int(z, np.concatenate([[z[0]], -z[:0:-1]]))[lag])
    A256 = A(r, 256) + A(eps, 256); A512 = A(r, 512) + A(eps, 512); A768 = A(r, 768) + A(eps, 768)
    cycA = lambda z: int(sum(z[j]*z[j+256] + z[j+256]*z[j+512] + z[j+512]*z[j+768] - z[j+768]*z[j] for j in range(256)))
    assert A512 == 0 and A768 == -A256 and A256 == cycA(r) + cycA(eps)
    for p in (0, 7):
        R = [rows(p + 256 * t) for t in range(4)]
        assert int(R[0] @ R[0]) == W and int(R[0] @ R[1]) == A256 and int(R[0] @ R[2]) == 0 and int(R[0] @ R[3]) == A768
        for sg in itertools.product((1, -1), repeat=4):
            b = sum(s_ * R_ for s_, R_ in zip(sg, R)); cc = sg[0]*sg[1] + sg[1]*sg[2] + sg[2]*sg[3] - sg[0]*sg[3]
            assert abs(cc) == 2 and int(b @ b) == 4 * W + 2 * cc * A256
    print(f"noise identity ok: {chiname} rep={rep} du={du} dv={dv} {mode}: w - Encode(m) = trunc(r s1 - eps s2) + e2 + delta_v (mod q); "
          f"W={W} A256={A256}; max|noise|/(q/4)={np.abs(noise).max()/(Q/4):.3f}; ||row_p||^2=W, <row_p,row_p+256>=A256, +512 -> 0, +768 -> -A256, V=4(W +- A256)")

# 5. local-limit bound P(<b,g>=x) <= (1+delta) phi_s(x) for primitive b: exact check at small sigma by direct convolution
def dg(sig, tail=12):
    k = np.arange(-int(tail * sig) - 1, int(tail * sig) + 2); p = np.exp(-k * k / (2 * sig * sig)); return k, p / p.sum()
for sig, b in ((2.0, (1, 2, 3)), (1.5, (2, 3)), (3.0, (1, 1, 2, 2))):
    pm = {0: 1.0}
    for bk in b:
        k, p = dg(sig); new = {}
        for x0, p0 in pm.items():
            if p0 < 1e-40: continue
            for kk, pp in zip(k, p): new[x0 + bk * int(kk)] = new.get(x0 + bk * int(kk), 0.0) + p0 * pp
        pm = new
    s = sig * sqrt(sum(x * x for x in b)); worst = max(p / (exp(-x * x / (2 * s * s)) / (s * sqrt(2 * pi))) for x, p in pm.items() if p > 1e-25)
    # delta for this small case: sum over nonzero projected lattice points, crude packing bound is useless at small sigma; report the ratio only
    print(f"local-limit check sigma={sig} b={b}: max_x P(X=x)/phi_s(x) = {worst:.6f}")
