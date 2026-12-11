#!/usr/bin/env python3
"""Reference extractor, revision E-1 / C-1 (IBE_BURN.md 3.10).  Research prototype: Python, not constant time.

REVISION E-1/C-1:
  setup(key)       builds the binary64 LDL tree ONCE with the pinned code, runs the per-key certificate on THAT
                   object (C0 equation, C1 exact norm test, C2 leaf widths: tree_cert.py; C3 centre bound for the
                   reduced target: centre_cert.py), normalises it with the pinned normalize_tree, checks that the
                   normalised leaves are bit-for-bit the widths C2 examined, and returns it.  Refuses otherwise.
  extract(st, c)   u0 = (-c F) mods q, u1 = (c f) mods q   (exact integers, coefficients in [-q/2, q/2])
                   t  = (fft(u0) / q, fft(u1) / q)          (binary64, pinned fft)
                   z  = ffSampling(t, checked tree) with SamplerZ revision C-1; the 2,048 returned integers are
                        stored directly as the coefficients of z0, z1 (fixed permutation, no arithmetic)
                   s  = ((u0 - q z0) g + (u1 - q z1) G, -(u0 - q z0) f - (u1 - q z1) F) / q
                        in exact integer arithmetic; the division is exact (asserted).
  Then s1 + s2 h = c mod q.  No floating-point value is rounded to produce s.
The recursion below performs the same binary64 operations in the same order as the pinned ffsampling_fft
(ffsampling.py, 5145a81); only the SamplerZ call and the recording of its outputs differ.
usage: FALCON_PY=... SIGMA_MODE=falcon python3 extract_e1.py seed n_ids   (benchmark against the original extractor)"""
import sys, os, json, time, math
_a = sys.argv; sys.argv = sys.argv[:1]
import numpy as np
import tree_cert as tc, centre_cert as cc
import ref_compare as rc
from ref_compare import N, Q, eb, fft, gram, ffldl_fft, normalize_tree, hid, negmul
from fft import split_fft, merge_fft, add_fft, sub_fft, mul_fft
import samplerz_c
REVISION = "E-1/C-1 (2026-12-11): reduced target, checked tree, exact output; sampler " + samplerz_c.REVISION
SIGMIN = eb.SIGMIN
ORDER = rc.ORDER                                  # (component, coefficient index) of the integer returned by each call

def rmul(a, b):
    """exact product in Z[x]/(x^N+1) on int64; the magnitude check makes overflow impossible"""
    a = np.asarray(a, dtype=np.int64); b = np.asarray(b, dtype=np.int64)
    assert int(np.abs(a).max()) * int(np.abs(b).max()) * N < 2 ** 62
    c = np.convolve(a, b); r = c[:N].copy(); r[:N-1] -= c[N:]; return r
def mods(x):
    x = np.asarray(x, dtype=np.int64) % Q; return np.where(x > Q // 2, x - Q, x)

def setup(key, seed=-1):
    f, g, F, G = [list(map(int, p)) for p in key[:4]]
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]
    T = ffldl_fft([[fft(p) for p in row] for row in gram(B)])
    o = {}; r2 = tc.run(seed, key=key, T=T, out=o); r3 = cc.certify(seed, key=key, T64=T)
    cert = {"C0": r2["fG-gF=q_exact"], "C1": r2["C1_exact_norm_test"], "C2": r2["C2_tree_test"], "C3": r3["reduced"]["C3"],
            "width_relerr_log2": r2["binary64 width relerr max log2"], "centre_bound_log2": r3["reduced"]["centre error bound log2"]}
    if not all(cert[k] for k in ("C0", "C1", "C2", "C3")): raise ValueError("key not certified: %r" % cert)
    normalize_tree(T, eb.SIGMA); leaves = []
    def walk(t):
        if len(t) == 3: walk(t[1]); walk(t[2])
        else: leaves.append(t[0])
    walk(T); assert leaves == o["s64"], "normalised leaves differ from the certified widths"
    return {"f": np.array(f, dtype=np.int64), "g": np.array(g, dtype=np.int64), "F": np.array(F, dtype=np.int64), "G": np.array(G, dtype=np.int64),
            "T": T, "cert": cert}

def _ffs(t, T, zs, rb):
    n = len(t[0])
    if n > 1:
        l10, T0, T1 = T
        z1 = merge_fft(_ffs(split_fft(t[1]), T1, zs, rb))
        t0b = add_fft(t[0], mul_fft(sub_fft(t[1], z1), l10))
        z0 = merge_fft(_ffs(split_fft(t0b), T0, zs, rb))
        return [z0, z1]
    a = samplerz_c.samplerz(t[0][0].real, T[0], SIGMIN, rb); b = samplerz_c.samplerz(t[1][0].real, T[0], SIGMIN, rb)
    zs.append(a); zs.append(b)
    return [[a], [b]]

def extract(st, c, rb=os.urandom, timing=None, want_z=False):
    f, g, F, G = st["f"], st["g"], st["F"], st["G"]; tm = time.perf_counter
    t0_ = tm(); c = np.asarray(c, dtype=np.int64); assert c.min() >= 0 and c.max() < Q
    u0 = mods(-rmul(c, F)); u1 = mods(rmul(c, f)); t1_ = tm()
    t = [[x / Q for x in fft([int(x) for x in u0])], [x / Q for x in fft([int(x) for x in u1])]]; t2_ = tm()
    zs = []; _ffs(t, st["T"], zs, rb); t3_ = tm()
    z = np.zeros((2, N), dtype=np.int64)
    for (k, i), v in zip(ORDER, zs): z[k, i] = v
    a0 = u0 - Q * z[0]; a1 = u1 - Q * z[1]
    w0 = rmul(a0, g) + rmul(a1, G); w1 = -rmul(a0, f) - rmul(a1, F)
    assert not (w0 % Q).any() and not (w1 % Q).any(), "(u - q z) B not divisible by q"
    s1 = w0 // Q; s2 = w1 // Q; t4_ = tm()
    if timing is not None: timing.append((t1_ - t0_, t2_ - t1_, t3_ - t2_, t4_ - t3_))
    return ([int(x) for x in s1], [int(x) for x in s2]) + ((z, u0, u1) if want_z else ())

if __name__ == "__main__":
    seed, nid = int(_a[1]), int(_a[2]); key = rc.getkey(seed); h = key[4]
    t = time.perf_counter(); st = setup(key, seed); res = {"revision": REVISION, "seed": seed, "ids": nid, "setup_with_certificate_s": time.perf_counter() - t, "cert": st["cert"]}
    # refusal test: the sheared key (F + 2^16 f, G + 2^16 g) passes C0, C1 and must be refused
    try:
        k2 = list(key); k2[2] = [int(a) + 65536 * int(b) for a, b in zip(key[2], key[0])]; k2[3] = [int(a) + 65536 * int(b) for a, b in zip(key[3], key[1])]
        setup(tuple(k2), seed); res["sheared_key_refused"] = False
    except ValueError as e: res["sheared_key_refused"] = True
    tim = []; sq = []; sizes = {k: [] for k in (10, 11, 12, 13)}; ok = True; coupled = True; zmax = 0
    fI, gI, FI, GI = [[int(x) for x in p] for p in key[:4]]
    for i in range(nid):
        c = hid(i); s1, s2, z, u0, u1 = extract(st, c, timing=tim, want_z=True)
        ok &= not ((np.array(s1, dtype=np.int64) + negmul(s2, h) - np.array(c)) % Q).any()
        sq.append(sum(x * x for x in s1) + sum(x * x for x in s2)); zmax = max(zmax, int(np.abs(z).max()))
        for k in sizes: sizes[k].append(len(eb.rice_encode(s2, k)))
        if i < 8:                                   # second formula, Python integers: s = (c, 0) - (z + m) B, m = (v - u) / q
            v0 = [-x for x in rc.exmul(c, FI)]; v1 = rc.exmul(c, fI)
            assert not any((a - int(b)) % Q for a, b in zip(v0 + v1, list(u0) + list(u1)))
            y0 = [int(z[0][j]) + (v0[j] - int(u0[j])) // Q for j in range(N)]; y1 = [int(z[1][j]) + (v1[j] - int(u1[j])) // Q for j in range(N)]
            r1 = [c[j] - a - b for j, (a, b) in enumerate(zip(rc.exmul(y0, gI), rc.exmul(y1, GI)))]
            r2 = [a + b for a, b in zip(rc.exmul(y0, fI), rc.exmul(y1, FI))]
            coupled &= (r1 == s1 and r2 == s2)
    tim = np.array(tim); tot = tim.sum(1)
    res.update({"preimage_relation_all": bool(ok), "both_formulas_agree_first_8": bool(coupled), "max_abs_z": zmax,
                "extract_s_mean": float(tot.mean()), "extract_s_median": float(np.median(tot)), "extract_s_max": float(tot.max()),
                "parts_s_mean (exact target, fft, sampling, exact output)": [float(x) for x in tim.mean(0)],
                "norm_ratio_mean": float(np.mean(np.sqrt(sq)) / (eb.SIGMA * math.sqrt(2 * N))), "norm_ratio_max": float(np.max(np.sqrt(sq)) / (eb.SIGMA * math.sqrt(2 * N))),
                "rice": {str(k): float(np.mean(v)) for k, v in sizes.items()}})
    kb = min(sizes, key=lambda k: np.mean(sizes[k])); res["pool_131072_MiB_mean"] = float(np.mean(sizes[kb])) * 131072 / 2 ** 20
    res["pool_131072_extract_hours_one_core"] = float(tot.mean()) * 131072 / 3600
    # original extractor (pinned sampler, pinned target, rounded output) on the same key, machine and identities
    B0 = [[gI, [-x for x in fI]], [GI, [-x for x in FI]]]; B0f = [[fft(p) for p in row] for row in B0]
    T0 = ffldl_fft([[fft(p) for p in row] for row in gram(B0)]); normalize_tree(T0, eb.SIGMA); to = []
    for i in range(nid):
        c = hid(i); t = time.perf_counter(); eb.extract(B0f, T0, c); to.append(time.perf_counter() - t)
    res["original_extract_s_mean_same_run"] = float(np.mean(to)); res["ratio_E1_over_original"] = float(tot.mean() / np.mean(to))
    print(json.dumps(res, indent=1))
