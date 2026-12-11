#!/usr/bin/env python3
"""Evidence for centre_cert.py (not part of the certificate): observed binary64 centre errors against a 200-bit
replay on the same integers, (a) pinned target on random and on adversarially aligned points c, (b) reduced target
(u0 = (-c F) mods q, u1 = (c f) mods q in exact integers), plus the preimage relation for (b).
The integers come from the pinned SamplerZ (the centre error given the integers does not depend on the sampler revision).
usage: FALCON_PY=... SIGMA_MODE=falcon python3 centre_test.py seed n_random"""
import sys, os, json, cmath, math
_a = sys.argv; sys.argv = sys.argv[:1]
import numpy as np, mpmath as mp
import ref_compare as rc
from ref_compare import N, Q, eb, fft, gram, ffldl_fft, normalize_tree, ffsampling_fft, hid, negmul, exmul, lg
from fft_constants import roots_dict
seed, nr = int(_a[1]), int(_a[2])
key = rc.getkey(seed); f, g, F, G, h = [list(map(int, p)) for p in key[:5]]
B0 = [[g, [-x for x in f]], [G, [-x for x in F]]]; B64 = [[fft(p) for p in row] for row in B0]
T = ffldl_fft([[fft(p) for p in row] for row in gram(B0)]); normalize_tree(T, eb.SIGMA)
ref = rc.Ref(key, 200)
def mods(x): x %= Q; return x - Q if x > Q // 2 else x
def aligned(j, phase):
    z = roots_dict[N][j]
    return [Q - 1 if (z ** -i * cmath.exp(1j * phase)).real > 0 else 0 for i in range(N)]
Ff = B64[1][1]; ffv = B64[0][1]
jF = max(range(N), key=lambda j: abs(Ff[j])); jf = max(range(N), key=lambda j: abs(ffv[j]))
points = [("hid(%d)" % i, hid(i)) for i in range(nr)] + [("all q-1", [Q - 1] * N), ("aligned to max |F|", aligned(jF, 0.0)),
          ("aligned to max |F|, phase 1", aligned(jF, 1.0)), ("aligned to max |f|", aligned(jf, 0.0)), ("alternating 0, q-1", [(Q - 1) * (i & 1) for i in range(N)])]
res = {"seed": seed, "pinned": [], "reduced": []}
for name, c in points:
    rec, v0, v1 = rc.extract64(B64, T, c); zl = [z for _, _, z in rec]
    log, _, _ = ref.run(c, zl)
    ce = max(abs(mp.mpf(rec[i][0]) - log[i][0]) for i in range(len(rec)))
    res["pinned"].append({"point": name, "centre_err_log2_max": lg(ce), "centre_abs_max": float(max(abs(l[0]) for l in log))})
    # reduced target
    u0 = [mods(-x) for x in exmul(c, F)]; u1 = [mods(x) for x in exmul(c, f)]
    t = [[x / Q for x in fft(u0)], [x / Q for x in fft(u1)]]
    rc._rec.clear(); ffsampling_fft(t, T, eb.SIGMIN, os.urandom); rec = list(rc._rec); zl = [z for _, _, z in rec]
    tr = [[x / Q for x in rc.rfft(u0, ref.R)], [x / Q for x in rc.rfft(u1, ref.R)]]
    log = []; rc.rsample(tr, ref.T, ref.R, iter(zl), log)
    ce = max(abs(mp.mpf(rec[i][0]) - log[i][0]) for i in range(len(rec)))
    w0 = [x + y for x, y in zip(exmul(u0, g), exmul(u1, G))]; w1 = [-x - y for x, y in zip(exmul(u0, f), exmul(u1, F))]
    assert not any(x % Q for x in w0 + w1)
    zb = rc.exact_zB(zl, key); s1 = [w0[k] // Q - zb[k] for k in range(N)]; s2 = [w1[k] // Q - zb[N + k] for k in range(N)]
    ok = not ((np.array(s1, dtype=np.int64) + negmul(s2, h) - np.array(c)) % Q).any()
    res["reduced"].append({"point": name, "centre_err_log2_max": lg(ce), "centre_abs_max": float(max(abs(l[0]) for l in log)),
                           "preimage_relation_holds": bool(ok), "norm_s": math.sqrt(sum(x * x for x in s1 + s2)),
                           "norm bound 1.1 sigma sqrt(2N)": 1.1 * eb.SIGMA * math.sqrt(2 * N)})
    print(name, res["pinned"][-1], res["reduced"][-1], flush=True)
res["max pinned log2"] = max(r["centre_err_log2_max"] for r in res["pinned"]); res["max reduced log2"] = max(r["centre_err_log2_max"] for r in res["reduced"])
json.dump(res, open(f"centre_test_seed{seed}.json", "w"), indent=1)
