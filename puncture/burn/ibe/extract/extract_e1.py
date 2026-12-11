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
Revision 2 (2026-12-11, after Ng): all integers of the target and output steps are Python integers; each ring
product picks int64 convolution or Python-integer schoolbook from the operand magnitudes before any narrowing
or multiplication, so the exact formula is available on every history and no extraction is refused.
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

FORCE_BIG = False                                 # test switch: take the Python-integer path everywhere
PATHS = {"int64": 0, "python": 0}
def rmul(a, b):
    """Exact product in Z[x]/(x^N+1).  a, b: lists of Python integers; returns a list of Python integers.
    Revision 2: the path is chosen from the Python-integer magnitudes BEFORE anything is narrowed or multiplied.
    int64 convolution only if N * max|a| * max|b| < 2^62 (then no partial sum can overflow); otherwise
    schoolbook multiplication on Python integers.  Never refuses."""
    ma = max(map(abs, a)); mb = max(map(abs, b))
    if ma == 0 or mb == 0: return [0] * N          # before the path choice: the product bound is 0 whatever the other operand's size
    if not FORCE_BIG and N * ma * mb < 2 ** 62:
        PATHS["int64"] += 1
        c = np.convolve(np.array(a, dtype=np.int64), np.array(b, dtype=np.int64)); r = c[:N].copy(); r[:N-1] -= c[N:]
        return [int(x) for x in r]
    PATHS["python"] += 1; return rc.exmul(a, b)
def mods(x):
    return [((v + Q // 2) % Q) - Q // 2 for v in x]          # Python integers, result in [-(q-1)/2, (q-1)/2]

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
    return {"f": f, "g": g, "F": F, "G": G, "T": T, "cert": cert}

def keygen_certified(rng, log=None):
    """The specified generator (IBE_BURN.md 3.9f): X <- extract_bench.keygen(rng); if setup(X) returns, output it;
    otherwise draw a fresh X from the same rng.  Samples X | S(X), S(X) = "setup returns on this platform".
    Returns (state, h, stats).  state is the object setup returned: its tree T is the one the certificate examined
    and is the one extract() uses; nothing is rebuilt.  h = g / f mod q (f is invertible: keygen checked it)."""
    stats = {"raw_proposals": 0, "candidates_reaching_setup": 0, "refusals": 0, "keygen_s": 0.0, "setup_s": 0.0, "refused_certs": []}
    while True:
        t = time.perf_counter(); f, g, F, G, tries = rc.keygen(rng); stats["keygen_s"] += time.perf_counter() - t
        stats["raw_proposals"] += tries; stats["candidates_reaching_setup"] += 1
        t = time.perf_counter()
        try: st = setup((f, g, F, G))
        except ValueError as e:
            stats["setup_s"] += time.perf_counter() - t; stats["refusals"] += 1; stats["refused_certs"].append(str(e))
            if log: log(stats)
            continue
        stats["setup_s"] += time.perf_counter() - t
        h = [int(x) for x in negmul(st["g"], rc.polyinv(st["f"]))]
        return st, h, stats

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
    t0_ = tm(); c = [int(x) for x in c]; assert min(c) >= 0 and max(c) < Q
    u0 = mods([-x for x in rmul(c, F)]); u1 = mods(rmul(c, f)); t1_ = tm()
    t = [[x / Q for x in fft(u0)], [x / Q for x in fft(u1)]]; t2_ = tm()
    zs = []; _ffs(t, st["T"], zs, rb); t3_ = tm()
    z = [[0] * N, [0] * N]                         # Python integers throughout: no narrowing of z or of q z
    for (k, i), v in zip(ORDER, zs): z[k][i] = int(v)
    a0 = [u - Q * v for u, v in zip(u0, z[0])]; a1 = [u - Q * v for u, v in zip(u1, z[1])]
    w0 = [x + y for x, y in zip(rmul(a0, g), rmul(a1, G))]; w1 = [-x - y for x, y in zip(rmul(a0, f), rmul(a1, F))]
    assert not any(x % Q for x in w0) and not any(x % Q for x in w1), "(u - q z) B not divisible by q"   # cannot fail (3.10a); kept as a self-check
    s1 = [x // Q for x in w0]; s2 = [x // Q for x in w1]; t4_ = tm()
    if timing is not None: timing.append((t1_ - t0_, t2_ - t1_, t3_ - t2_, t4_ - t3_))
    return (s1, s2) + ((z, u0, u1) if want_z else ())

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
        sq.append(sum(x * x for x in s1) + sum(x * x for x in s2)); zmax = max(zmax, max(abs(x) for r in z for x in r))
        for k in sizes: sizes[k].append(len(eb.rice_encode(s2, k)))
        if i < 8:                                   # second formula, Python integers: s = (c, 0) - (z + m) B, m = (v - u) / q
            v0 = [-x for x in rc.exmul(c, FI)]; v1 = rc.exmul(c, fI)
            assert not any((a - int(b)) % Q for a, b in zip(v0 + v1, list(u0) + list(u1)))
            y0 = [int(z[0][j]) + (v0[j] - int(u0[j])) // Q for j in range(N)]; y1 = [int(z[1][j]) + (v1[j] - int(u1[j])) // Q for j in range(N)]
            r1 = [c[j] - a - b for j, (a, b) in enumerate(zip(rc.exmul(y0, gI), rc.exmul(y1, GI)))]
            r2 = [a + b for a, b in zip(rc.exmul(y0, fI), rc.exmul(y1, FI))]
            coupled &= (r1 == s1 and r2 == s2)
    paths = dict(PATHS)
    # fallback test: same randomness through both integer paths must give the same s
    import random, hashlib
    def stream(seed):
        st_ = {"k": 0}
        def rb(n):
            out = hashlib.shake_256(seed + st_["k"].to_bytes(8, "little")).digest(n); st_["k"] += 1; return out
        return rb
    same = True
    for i in range(2):
        a = extract(st, hid(i), rb=stream(b"fb%d" % i)); globals()["FORCE_BIG"] = True
        b = extract(st, hid(i), rb=stream(b"fb%d" % i)); globals()["FORCE_BIG"] = False; same &= (a == b)
    res["python_integer_path_agrees (2 identities, same randomness)"] = bool(same); res["products by path in the timed run"] = paths
    res["rmul zero operand with 2^100 entries"] = (rmul([0] * N, [2 ** 100] * N) == [0] * N and rmul([2 ** 100] * N, [0] * N) == [0] * N)
    res["rmul 2^100 entries agrees with schoolbook"] = (rmul([2 ** 100 + j for j in range(N)], [3 - j for j in range(N)]) == rc.exmul([2 ** 100 + j for j in range(N)], [3 - j for j in range(N)]))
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
