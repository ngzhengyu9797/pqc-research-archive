#!/usr/bin/env python3
"""N = 2048 pilot P2: C0-C3 setup, E-1/C-1 extraction and four-slot shared-coin decryption on keys of the P2 generator
(exact reduction at every degree; PILOT2_N2048.md).  Exploratory; nothing is adopted.  Same as pilot_setup.py (P1) except
for the generator (n2048_p2) and the decryption test.  tree_cert.py, centre_cert.py, extract_e1.py, samplerz_c.py unmodified.
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p2_setup.py regress seed n_ids [n_bodies]   key read from $KEYDIR (p2_solver.py)
       FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p2_setup.py fresh   seed n_ids [n_bodies]   generator run from default_rng(seed):
              X <- keygen_bounded(rng); if setup(X) returns, output it; otherwise draw a fresh X from the same rng.
Every proposal's refusal reason and every setup refusal (with its certificate values) is recorded."""
import sys, os, json, time, math, pickle, traceback
a = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p2, n2048
import numpy as np
import extract_e1 as e1, ref_compare as rc, tree_cert as tc, centre_cert as cc
from n2048 import eb
mode, seed, nid = a[1], int(a[2]), int(a[3]); nbody = int(a[4]) if len(a) > 4 else nid; N, Q = eb.N, eb.Q; bits = Q.bit_length()
assert rc.keygen is n2048.keygen_bounded and (rc.N, rc.Q, tc.N, cc.N, e1.N) == (N, Q, N, N, N) and len(rc.ORDER) == 2 * N
res = {"mode": mode, "seed": seed, "N": N, "q": Q, "eta": eb.SIGMIN, "sigma": eb.SIGMA, "revision": e1.REVISION, "generator": "P2: exact reduction at degrees %r, no pass limit" % (n2048.EXACT_DEGREES,)}
def full(key, seed):
    """setup with the complete tree and centre reports kept (setup itself only keeps the verdicts)"""
    f, g, F, G = [list(map(int, p)) for p in key[:4]]
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]; T = e1.ffldl_fft([[e1.fft(p) for p in row] for row in e1.gram(B)])
    r2 = tc.run(seed, key=key, T=T); r3 = cc.certify(seed, key=key, T64=T); r3.pop("pinned", None)
    return r2, r3
def try_setup(key):
    t = time.perf_counter()
    try: st = e1.setup(key, seed); return st, {"returned": True, "cert": st["cert"], "setup_s": time.perf_counter() - t}
    except ValueError as e: return None, {"returned": False, "reason": str(e), "setup_s": time.perf_counter() - t}
    except AssertionError as e: return None, {"returned": False, "reason": "assertion: " + traceback.format_exc().strip().splitlines()[-2].strip() + " " + str(e), "setup_s": time.perf_counter() - t}
if mode == "regress":
    key = rc.getkey(seed); st, rec = try_setup(key); res["setup"] = rec; res["raw_proposals"] = key[5]
else:
    rng = np.random.default_rng(seed); log = []; res["candidates"] = []; t0 = time.perf_counter(); st = None
    while st is None:
        t = time.perf_counter(); f, g, F, G, tries = n2048.keygen_bounded(rng, log); kg = time.perf_counter() - t
        key = (f, g, F, G); st, rec = try_setup(key); rec["keygen_s"] = kg; rec["proposals"] = tries; res["candidates"].append(rec)
    res["proposal reasons, in order"] = log; res["generator_s"] = time.perf_counter() - t0; res["setup"] = res["candidates"][-1]
    res["exact steps"] = len(n2048_p2.RESID); mr = {}
    for n_, r_ in n2048_p2.RESID: mr[n_] = max(mr.get(n_, 0.0), r_)
    res["max |residual| by degree, all solver calls (recomputed from each output; asserted in [-1/2, 1/2))"] = {str(k): v for k, v in sorted(mr.items())}
    res["max gap bits by degree, all solver calls"] = {str(k): max(g_ for n_, g_, _, _ in n2048.STATS if n_ == k) for k in sorted({n_ for n_, _, _, _ in n2048.STATS})}
    h = [int(x) for x in eb.negmul(g, eb.polyinv(f))]
    pickle.dump((f, g, F, G, h, len(log)), open(os.path.join(os.environ["KEYDIR"], "fresh_%d.pickle" % seed), "wb")); key = (f, g, F, G, h, len(log))
if st is not None:
    r2, r3 = full(key, seed); res["tree_cert"] = r2; res["centre_cert"] = r3
    f, g, F, G = st["f"], st["g"], st["F"], st["G"]; h = key[4]
    assert not ((eb.negmul(f, h) - np.array(g)) % Q).any()
    res["max |F|, |G|"] = [max(map(abs, F)), max(map(abs, G))]; res["max |f|, |g|"] = [max(map(abs, f)), max(map(abs, g))]
    # E-1/C-1 extraction: timing, preimage relation in exact integers, sizes
    tim = []; sq = []; ks = (10, 11, 12, 13, 14); sizes = {k: [] for k in ks}; ok = True; zmax = 0; keys = []; s2max = 0
    for i in range(nid):
        c = eb.hid(i); s1, s2, z, u0, u1 = e1.extract(st, c, timing=tim, want_z=True)
        lhs = [x + y - w for x, y, w in zip(s1, rc.exmul(s2, h), c)]; ok &= not any(v % Q for v in lhs)
        sq.append(sum(x * x for x in s1) + sum(x * x for x in s2)); zmax = max(zmax, max(abs(x) for r in z for x in r)); s2max = max(s2max, max(map(abs, s2))); keys.append(s2)
        for k in ks:
            enc = eb.rice_encode(s2, k); sizes[k].append(len(enc))
            if i < 2: assert eb.rice_decode(enc, k, N) == s2
    if nid:
        tim = np.array(tim); tot = tim.sum(1); kb = min(ks, key=lambda k: np.mean(sizes[k])); s2a = np.array(keys, dtype=np.float64)
        res["extract"] = {"ids": nid, "preimage_relation_all (exact integers)": bool(ok), "max_abs_z": zmax, "s2_max_abs": s2max, "extract_s_mean": float(tot.mean()), "extract_s_median": float(np.median(tot)), "extract_s_max": float(tot.max()),
            "parts_s_mean (exact target, fft, sampling, exact output)": [float(x) for x in tim.mean(0)], "products by path": dict(e1.PATHS),
            "norm_ratio_mean": float(np.mean(np.sqrt(sq)) / (eb.SIGMA * math.sqrt(2 * N))), "norm_ratio_max": float(np.max(np.sqrt(sq)) / (eb.SIGMA * math.sqrt(2 * N))),
            "s2_std_over_sigma": float(s2a.std() / eb.SIGMA), "rice_k": kb, "rice_bytes_mean": float(np.mean(sizes[kb])), "rice_bytes_max": int(max(sizes[kb])),
            "s2_gaussian_entropy_bytes": N * 0.5 * math.log2(2 * math.pi * math.e * s2a.var()) / 8,
            "pool_MiB": {str(n): float(np.mean(sizes[kb])) * n / 2 ** 20 for n in (131072, 65536, 32768)},
            "pool_extract_core_hours_python": {str(n): float(tot.mean()) * n / 3600 for n in (131072, 65536, 32768)}}
        # honest four-slot encrypt / decrypt with SHARED sender coins: one (m, r, e1) and one u per body, four distinct
        # slots chosen by SHAKE-256(packed u, H(h)) among the nid extracted identities, fresh e2 per slot, each slot
        # decrypted with its own extracted s2.  Finite regression: no information about the tail.
        import hashlib
        comp = lambda v, d: ((v.astype(np.int64) << d) + Q // 2) // Q % (1 << d)
        decomp = lambda z, d: (z.astype(np.int64) * Q + (1 << (d - 1))) >> d
        rng2 = np.random.default_rng([abs(seed), 8]); du = bits; dec = {}; M = (Q + 1) // 2; Hh = hashlib.sha3_256(np.array(h, dtype="<u4").tobytes()).digest()
        pts = [eb.hid(i) for i in range(nid)]; d = lambda n: rng2.integers(0, 2, (2, n)).sum(0) - rng2.integers(0, 2, (2, n)).sum(0)
        def slots(u):
            x = hashlib.shake_256(b"IB-BP P2 test Hs" + u.astype("<u4").tobytes() + Hh).digest(256); S = []; k = 0
            while len(S) < 4:
                v = int.from_bytes(x[4 * k:4 * k + 4], "little") % nid; k += 1          # test hash only (modulo bias irrelevant here)
                if v not in S: S.append(v)
            return S
        rows = (("config 1: du %d, dv 3, rep 1" % du, 3, 1), ("config 2: du %d, dv 4, rep 1" % du, 4, 1)) if bits == 24 else (("config 3: du %d, dv 3, rep 2" % du, 3, 2),)
        for name, dv, rep in rows:
            errs = 0; worst = 0.0; bad_slots = 0; all4 = 0; used = set()
            for b in range(nbody):
                rr, e_1, m = d(N), d(N), rng2.integers(0, 2, 256); pos = np.concatenate([np.arange(256) + t * (N // 2) for t in range(rep)])
                y = (eb.negmul(rr, h) + e_1) % Q; u = comp(y, du); ud = decomp(u, du); assert (ud == y).all(); S = slots(u); assert len(set(S)) == 4; nb = 0
                for i in S:
                    e_2 = d(len(pos)); v = comp((eb.negmul(rr, pts[i])[pos] + e_2 + np.tile(m, rep) * M) % Q, dv)
                    w = (decomp(v, dv) - eb.negmul(keys[i], ud)[pos]) % Q
                    if rep == 1: out = ((w + Q // 4) % Q) // M
                    else: out = (np.minimum(w, Q - w).reshape(rep, 256).sum(0) >= (Q - 1) // 2).astype(int)
                    e = int((out != m).sum()); errs += e; nb += e > 0; nz = (w - np.tile(m, rep) * M) % Q; worst = max(worst, float(np.minimum(nz, Q - nz).max()) / (Q / 4)); used.add(i)
                bad_slots += nb; all4 += nb == 4
            dec[name] = {"bodies (one u, shared r, e1)": nbody, "slot decryptions": 4 * nbody, "distinct slots used": len(used), "bits": 1024 * nbody, "bit_errors": errs, "slots with an error": bad_slots, "bodies with all four slots wrong": all4,
                         "worst_noise_over_q4": worst, "ciphertext_bytes": 32 + (N * du + 4 * 256 * rep * dv + 7) // 8}
        res["decrypt four-slot shared coins"] = dec
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p2_%s_q%d_%d%s.json" % (mode, Q, seed, os.environ.get("TAG", ""))), "w"), indent=1)
print(json.dumps({k: res[k] for k in ("mode", "seed", "q", "setup")}))
