#!/usr/bin/env python3
"""Refusal rate of extract_e1.setup on fresh outputs of extract_bench.keygen (IBE_BURN.md 3.9f).
Each worker j uses the independent generator SeedSequence(ROOT).spawn(n)[j], draws ONE candidate with keygen and
runs setup once on it (no retry, so every candidate is counted whether or not it is refused).
usage: FALCON_PY=... SIGMA_MODE=falcon python3 gen_measure.py n_candidates n_procs"""
import sys, json, time, hashlib
_a = sys.argv[:]; sys.argv = sys.argv[:1]
import numpy as np
from multiprocessing import Pool
ROOT = 2026121101
def one(j_n):
    j, n = j_n
    import extract_e1 as e1, ref_compare as rc
    rng = np.random.default_rng(np.random.SeedSequence(ROOT).spawn(n)[j])
    t = time.perf_counter(); f, g, F, G, tries = rc.keygen(rng); tk = time.perf_counter() - t
    r = {"candidate": j, "raw_proposals": tries, "keygen_s": tk, "fg_sha256": hashlib.sha256(repr((f, g)).encode()).hexdigest()}
    t = time.perf_counter()
    try: st = e1.setup((f, g, F, G)); r["refused"] = False; r["cert"] = st["cert"]
    except ValueError as e: r["refused"] = True; r["cert"] = str(e)
    r["setup_s"] = time.perf_counter() - t
    if not r["refused"] and j < 4:                 # the returned state extracts: preimage relation on 2 identities
        h = [int(x) for x in rc.negmul(st["g"], rc.polyinv(st["f"]))]; ok = True
        for i in range(2):
            c = rc.hid(i); s1, s2 = e1.extract(st, c)
            ok &= not ((np.array(s1, dtype=np.int64) + rc.negmul(s2, h) - np.array(c)) % rc.Q).any()
        r["preimage_ok"] = bool(ok)
    print(json.dumps({k: r[k] for k in ("candidate", "raw_proposals", "refused", "keygen_s", "setup_s")}), flush=True)
    return r
if __name__ == "__main__":
    n, procs = int(_a[1]), int(_a[2]); t = time.perf_counter()
    with Pool(procs) as p: rs = p.map(one, [(j, n) for j in range(n)], chunksize=1)
    ref = sum(r["refused"] for r in rs)
    out = {"revision": "keygen then setup, one setup call per candidate", "root_seed": ROOT, "candidates_reaching_setup": n,
           "raw_proposals": sum(r["raw_proposals"] for r in rs), "refusals": ref,
           "keygen_s_total": sum(r["keygen_s"] for r in rs), "setup_s_total": sum(r["setup_s"] for r in rs),
           "wall_s": time.perf_counter() - t, "procs": procs,
           "one_sided_95_upper_if_zero": (1 - 0.05 ** (1 / n)) if ref == 0 else None, "candidates": rs}
    json.dump(out, open("gen_measure_%d.json" % n, "w"), indent=1)
    print({k: v for k, v in out.items() if k != "candidates"})
