#!/usr/bin/env python3
"""Families 379 (finite Fourier transforms, integer multiplication): what the archive's exact arithmetic costs at the
real sizes, measured, against conventional exact alternatives.  Public vectors only (fixed NumPy seeds); every product
is compared for exact equality.  None of the manuscripts' asymptotic circuits/machines is implemented here (they come
with unspecified constants); this measures the baseline any such claim would have to beat.
 A. negacyclic product in (Z/q)[x]/(x^2048+1), both q: twist by a primitive 4096th root + 2048-point radix-2 NTT (NumPy
    uint64), against python-flint nmod_poly and against the integer product reduced mod q.  Setup (root tables) timed
    separately; batch of 64 products vectorised.
 B. exact integer negacyclic products at the eleven tower levels with the operand sizes the NTRU solver meets
    (n = 2048 / 2^k, coefficients of f's field norms; partner of the same size): the archive's ntrugen.karamul against
    python-flint fmpz_poly (FLINT chooses Kronecker / Schoenhage-Strassen FFT).
 C. field norm tower N(f) level by level: ntrugen.field_norm against flint.
usage: python3 bench_mul.py > out/bench_mul.json"""
import sys, time, json, tracemalloc, resource
import numpy as np
sys.path.insert(0, "/home/ubuntu/repos/falcon.py")
from flint import fmpz_poly, nmod_poly
import ntrugen
from m1common import propose
N = 2048
def best(fn, reps=5):
    ts = []
    for _ in range(reps):
        t = time.perf_counter(); r = fn(); ts.append(time.perf_counter() - t)
    return min(ts), r
def peak(fn):
    tracemalloc.start(); fn(); p = tracemalloc.get_traced_memory()[1]; tracemalloc.stop(); return p
# ---------- A
def setup(q):
    for h in range(2, q):
        psi = pow(h, (q - 1) // (2 * N), q)
        if pow(psi, N, q) == q - 1: break
    pw = np.array([pow(psi, i, q) for i in range(N)], dtype=np.uint64)
    ipw = np.array([pow(psi, -i, q) * pow(N, -1, q) % q for i in range(N)], dtype=np.uint64)
    w = psi * psi % q; tabs = []; itabs = []; m = N
    while m > 1:
        wm = pow(w, N // m, q)
        tabs.append(np.array([pow(wm, i, q) for i in range(m // 2)], dtype=np.uint64))
        itabs.append(np.array([pow(wm, -i, q) for i in range(m // 2)], dtype=np.uint64)); m //= 2
    return pw, ipw, tabs, itabs
def fwd(a, tabs, q):                      # Gentleman-Sande, natural -> bit-reversed; a has shape (..., N)
    Q = np.uint64(q); m = N; sh = a.shape[:-1]
    for t in tabs:
        a = a.reshape(sh + (N // m, m)); u = a[..., :m // 2]; v = a[..., m // 2:]
        a = np.concatenate(((u + v) % Q, ((u + Q - v) * t) % Q), axis=-1); m //= 2
    return a.reshape(sh + (N,))
def inv(a, itabs, q):                     # Cooley-Tukey, bit-reversed -> natural
    Q = np.uint64(q); m = 2; sh = a.shape[:-1]
    for t in reversed(itabs):
        a = a.reshape(sh + (N // m, m)); u = a[..., :m // 2]; v = (a[..., m // 2:] * t) % Q
        a = np.concatenate(((u + v) % Q, (u + Q - v) % Q), axis=-1); m *= 2
    return a.reshape(sh + (N,))
def ntt_mul(a, b, S, q):
    pw, ipw, tabs, itabs = S; Q = np.uint64(q)
    A = fwd((a * pw) % Q, tabs, q); B = fwd((b * pw) % Q, tabs, q)
    return (inv((A * B) % Q, itabs, q) * ipw) % Q
def negac(c, n):                          # reduce a list of length <= 2n-1 mod x^n + 1
    c = list(c) + [0] * (2 * n - len(c)); return [c[i] - c[i + n] for i in range(n)]
out = {"A": [], "B": [], "C": [], "note": "times are best of 5 wall-clock seconds on the session VM; memory = tracemalloc peak bytes (Python-level allocations only; FLINT's internal memory is not seen by tracemalloc)"}
for q, seed in ((16760833, 2026121600), (8380417, 2026121601)):
    rng = np.random.default_rng(seed); pairs = [propose(rng, q) for _ in range(64)]
    t_setup, S = best(lambda: setup(q), 3)
    fa = np.array([[x % q for x in p[0]] for p in pairs], dtype=np.uint64); ga = np.array([[x % q for x in p[1]] for p in pairs], dtype=np.uint64)
    mod = nmod_poly([1] + [0] * (N - 1) + [1], q)
    t1, r1 = best(lambda: ntt_mul(fa[0], ga[0], S, q))
    t64, r64 = best(lambda: ntt_mul(fa, ga, S, q))
    fp = [nmod_poly([int(x) for x in fa[i]], q) for i in range(64)]; gp = [nmod_poly([int(x) for x in ga[i]], q) for i in range(64)]
    tf, rf = best(lambda: (fp[0] * gp[0]) % mod)
    tf64, rf64 = best(lambda: [(fp[i] * gp[i]) % mod for i in range(64)])
    zf = [fmpz_poly(p[0]) for p in pairs]; zg = [fmpz_poly(p[1]) for p in pairs]
    tz, rz = best(lambda: zf[0] * zg[0])
    ref = [[int(x) % q for x in negac([int(c) for c in (zf[i] * zg[i]).coeffs()], N)] for i in range(64)]
    eq = all([int(x) for x in r64[i]] == ref[i] for i in range(64)) and [int(x) for x in r1] == ref[0] \
        and all((rf64[i].coeffs() + [0] * N)[:N] == [x for x in ref[i]] or [int(c) for c in rf64[i].coeffs()] + [0] * (N - len(rf64[i].coeffs())) == ref[i] for i in range(64))
    out["A"].append({"q": q, "seed": seed, "setup seconds (root tables, once per q)": t_setup,
                     "twisted radix-2 NTT (NumPy), 1 product": t1, "same, batch of 64, per product": t64 / 64,
                     "flint nmod_poly mul + reduce, 1 product": tf, "same, 64 products, per product": tf64 / 64,
                     "flint fmpz_poly integer product (unreduced), 1 product": tz,
                     "products needed to amortise NTT setup against flint nmod (batched NTT)": (t_setup / (tf64 / 64 - t64 / 64)) if tf64 > t64 else None,
                     "peak bytes, NTT batch of 64": peak(lambda: ntt_mul(fa, ga, S, q)),
                     "all 64 products exactly equal across the three methods": bool(eq)})
# ---------- B, C
rng = np.random.default_rng(2026121602); f, g = propose(rng, 16760833)
lv_f = [f]; lv_g = [g]
while len(lv_f[-1]) > 1:
    lv_f.append(ntrugen.field_norm(lv_f[-1])); lv_g.append(ntrugen.field_norm(lv_g[-1]))
for k in range(0, 12):
    a, b = lv_f[k], lv_g[k]; n = len(a)
    bits = max(abs(x).bit_length() for x in a)
    if n == 1:
        tk, rk = best(lambda: [a[0] * b[0]]); tfz, rfz = tk, rk; same = True; pk = 0
    else:
        reps = 1 if k < 3 else 3
        tk, rk = best(lambda: ntrugen.karamul(a, b), reps)
        A, Bp = fmpz_poly(a), fmpz_poly(b)
        tfz, rfz = best(lambda: A * Bp, 5)
        same = [int(x) for x in negac([int(c) for c in rfz.coeffs()], n)] == [int(x) for x in rk]
        pk = peak(lambda: ntrugen.karamul(a, b)) if k >= 3 else None
    out["B"].append({"tower level k": k, "n": n, "max coefficient bits": bits, "ntrugen.karamul seconds": tk,
                     "flint fmpz_poly seconds (product, before the x^n+1 fold)": tfz, "ratio": tk / tfz if tfz else None,
                     "karamul tracemalloc peak bytes": pk, "exactly equal": bool(same)})
def fn_flint(a):
    n = len(a); e = fmpz_poly(a[0::2]); o = fmpz_poly(a[1::2]); h = n // 2
    ee = negac([int(c) for c in (e * e).coeffs()], h) if h > 0 else []; oo = negac([int(c) for c in (o * o).coeffs()], h)
    return [ee[i] - (oo[i - 1] if i else -oo[h - 1]) for i in range(h)]
tot_k = tot_f = 0
for k in range(0, 11):
    a = lv_f[k]
    tk, rk = best(lambda: ntrugen.field_norm(a), 1 if k < 3 else 3); tfz, rfz = best(lambda: fn_flint(a), 3)
    tot_k += tk; tot_f += tfz
    out["C"].append({"level": k, "n": len(a), "ntrugen.field_norm seconds": tk, "flint-based seconds": tfz, "exactly equal": [int(x) for x in rk] == [int(x) for x in rfz]})
out["C total"] = {"ntrugen": tot_k, "flint": tot_f}
out["max RSS kB of this process"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(out, indent=1))
