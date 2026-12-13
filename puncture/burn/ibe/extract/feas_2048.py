#!/usr/bin/env python3
"""N = 2048 feasibility measurement (FEASIBILITY_N2048.md).  Prototype only; nothing here is certified.
Runs the UNMODIFIED code of extract_bench.py with three textual substitutions (N, Q, and the identity-hash mask and
byte width for a 24-bit modulus), after adding the 2048-th FFT roots that falcon.py's table lacks.
The extractor is the falcon.py baseline (ffsampling_fft + its samplerz), NOT E-1/C-1; setup / C0-C3 are not run.
usage: FALCON_PY=... python3 feas_2048.py Q n_keys n_extract seed"""
import sys, os, time, json, cmath, types, hashlib
from math import sqrt, log, pi, log2, e
a = sys.argv[:]; sys.argv = sys.argv[:1]
Qn, NK, NE, SEED = int(a[1]), int(a[2]), int(a[3]), int(a[4]); Nn = 2048
sys.path.insert(0, os.environ["FALCON_PY"])
import fft_constants
r = fft_constants.roots_dict[1024]; fft_constants.roots_dict[2048] = [s * cmath.sqrt(w) for w in r for s in (1, -1)]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "extract_bench.py")).read()
def sub(s, x, y):
    assert s.count(x) == 1, x; return s.replace(x, y)
src = sub(src, "N, Q = 1024, 8380417", "N, Q = %d, %d" % (Nn, Qn))
bits = Qn.bit_length(); assert bits in (23, 24)
src = sub(src, "& 0x7FFFFF", "& 0x%X" % ((1 << bits) - 1))           # rejection from the smallest power of two above Q
os.environ["SIGMA_MODE"] = "falcon"
eb = types.ModuleType("eb2048"); eb.__file__ = "extract_bench.py"; exec(compile(src, "extract_bench.py[N=2048]", "exec"), eb.__dict__)
import numpy as np
from fft import fft, ifft, mul, add, sub as psub
from ffsampling import gram, ffldl_fft
from falcon import normalize_tree
import ntrugen
N, Q = eb.N, eb.Q; assert (N, Q) == (Nn, Qn) and (Q - 1) % (2 * N) == 0
ETA = (1 / pi) * sqrt(log(4 * N * (1 + 2.0 ** 36)) / 2); eb.SIGMIN = ETA; eb.SIGMA = ETA * 1.17 * sqrt(Q)   # Falcon's formula at N = 2048
res = {"N": N, "q": Q, "eta": ETA, "sigma": eb.SIGMA, "keys": []}
# FFT self-test at n = 2048: round trip and negacyclic product against exact integer arithmetic
rng = np.random.default_rng(SEED); x = [int(v) for v in rng.integers(-100, 101, N)]; y = [int(v) for v in rng.integers(-100, 101, N)]
assert max(abs(u - v) for u, v in zip(ifft(fft(x)), x)) < 1e-9
c = np.convolve(np.array(x, dtype=object), np.array(y, dtype=object)); ex = [int(c[i]) - (int(c[i + N]) if i + N < len(c) else 0) for i in range(N)]
res["fft_2048_max_product_error"] = float(max(abs(u - v) for u, v in zip(mul(x, y), ex))); assert res["fft_2048_max_product_error"] < 1e-3
# identity hash: every output below Q, acceptance rate
t = time.perf_counter(); pts = [eb.hid(i) for i in range(8)]; res["hid_s"] = (time.perf_counter() - t) / 8
assert all(0 <= v < Q for p in pts for v in p) and all(len(p) == N for p in pts); res["hid_acceptance_rate_exact"] = Q / (1 << bits)
comp = lambda v, d: ((v.astype(np.int64) << d) + Q // 2) // Q % (1 << d)
decomp = lambda z, d: (z.astype(np.int64) * Q + (1 << (d - 1))) >> d
for k in range(NK):
    t = time.perf_counter(); f, g, F, G, tries = eb.keygen(rng); kg = time.perf_counter() - t
    # C0 in exact integers
    fa, ga, Fa, Ga = (np.array(p, dtype=object) for p in (f, g, F, G))
    def nm(u, v):
        c = np.convolve(u, v); return [int(c[i]) - (int(c[i + N]) if i + N < len(c) else 0) for i in range(N)]
    lhs = [u - v for u, v in zip(nm(fa, Ga), nm(ga, Fa))]; assert lhs[0] == Q and not any(lhs[1:])
    t = time.perf_counter(); h = eb.polyinv(f); h = [int(v) for v in eb.negmul(g, h)]; hs = time.perf_counter() - t
    assert not ((eb.negmul(f, h) - np.array(g)) % Q).any()
    t = time.perf_counter()
    B0 = [[g, [-v for v in f]], [G, [-v for v in F]]]; B0_fft = [[fft(p) for p in row] for row in B0]
    T = ffldl_fft([[fft(p) for p in row] for row in gram(B0)])
    leaves = []
    def walk(tr):
        if len(tr) == 3: walk(tr[1]); walk(tr[2])
        else: leaves.append(tr[0].real)
    walk(T); normalize_tree(T, eb.SIGMA); tree_s = time.perf_counter() - t
    lw = [eb.SIGMA / sqrt(v) for v in leaves]
    rec = {"raw_proposals": tries, "keygen_s": kg, "h_s": hs, "tree_s": tree_s, "norm_fg": sqrt(sum(v * v for v in f + g)),
           "max|F,G|_bits": max(abs(v) for v in F + G).bit_length(), "gs_norm_over_1.17^2q": ntrugen.gs_norm(f, g, Q) / (1.17 ** 2 * Q),
           "leaf_width_min": min(lw), "leaf_width_max": max(lw), "leaf_width_max_allowed_by_base_sampler": 1.8205,
           "max|basis FFT entry|_bits": log2(max(abs(z) for row in B0_fft for p in row for z in p))}
    times, sq, sizes, mx, keys = [], [], {kk: [] for kk in (9, 10, 11, 12, 13)}, 0, []
    for i in range(NE):
        pt = eb.hid(i); t = time.perf_counter(); s1, s2 = eb.extract(B0_fft, T, pt); times.append(time.perf_counter() - t)
        assert not ((np.array(s1, dtype=np.int64) + eb.negmul(s2, h) - np.array(pt)) % Q).any()
        sq.append(sum(v * v for v in s1) + sum(v * v for v in s2)); mx = max(mx, max(abs(v) for v in s2)); keys.append(s2)
        for kk in sizes: sizes[kk].append(len(eb.rice_encode(s2, kk)))
    if NE:
        kb = min(sizes, key=lambda kk: np.mean(sizes[kk])); s2a = np.array(keys, dtype=np.float64)
        rec.update({"extract_s_mean": float(np.mean(times)), "extract_s_min": float(min(times)), "norm_ratio_mean": float(np.mean(np.sqrt(sq)) / (eb.SIGMA * sqrt(2 * N))),
            "s2_std_over_sigma": float(s2a.std() / eb.SIGMA), "s2_max_abs": int(mx), "rice_k": kb, "rice_bytes_mean": float(np.mean(sizes[kb])), "rice_bytes_max": int(max(sizes[kb])),
            "s2_gaussian_entropy_bytes": N * 0.5 * log2(2 * pi * e * s2a.var()) / 8,
            "pool_MiB": {str(n): float(np.mean(sizes[kb])) * n / 2 ** 20 for n in (131072, 65536, 32768, 16384)},
            "pool_extract_core_hours_python": {str(n): float(np.mean(times)) * n / 3600 for n in (131072, 65536, 32768, 16384)}})
        # honest encrypt / decrypt, rep 1 (message on coefficients 0..255) and rep 2 (copies at j and j + N/2); finite, no tail information
        du = bits; dec = {}
        for name, dv, rep in (("dv3 rep1", 3, 1), ("dv4 rep1", 4, 1), ("dv3 rep2", 3, 2)):
            errs = 0; worst = 0.0; M = (Q + 1) // 2
            for i in range(NE):
                pt = eb.hid(i); s2 = keys[i]; d = lambda n: rng.integers(0, 2, (2, n)).sum(0) - rng.integers(0, 2, (2, n)).sum(0)
                rr, e1, m = d(N), d(N), rng.integers(0, 2, 256); pos = np.concatenate([np.arange(256) + t * (N // 2) for t in range(rep)]); e2 = d(len(pos))
                u = comp((eb.negmul(rr, h) + e1) % Q, du); assert (decomp(u, du) == (eb.negmul(rr, h) + e1) % Q).all()
                v = comp((eb.negmul(rr, pt)[pos] + e2 + np.tile(m, rep) * M) % Q, dv)
                w = (decomp(v, dv) - eb.negmul(s2, decomp(u, du))[pos]) % Q
                if rep == 1: out = ((w + Q // 4) % Q) // M
                else:
                    yv = np.minimum(w, Q - w).reshape(rep, 256).sum(0); out = (yv >= (Q - 1) // 2).astype(int)
                errs += int((out != m).sum()); nz = (w - np.tile(m, rep) * M) % Q; worst = max(worst, float(np.minimum(nz, Q - nz).max()) / (Q / 4))
            dec[name] = {"trials": NE, "bit_errors": errs, "worst_noise_over_q4": worst}
        rec["decrypt"] = dec
    res["keys"].append(rec); print(json.dumps(rec), flush=True)
json.dump(res, open("feas_2048_q%d.json" % Q, "w"), indent=1)
