#!/usr/bin/env python3
"""Finite sanity test of low-order statistics of h = g/f (IBE_BURN.md 4d, Part A).  NOT evidence of pseudorandomness:
it can only detect a gross one-coordinate bias.  Keys here pass keygen's norm test and both invertibility tests;
ntru_solve and setup are NOT run (too slow for this many keys), so this is the proposal law after the first two
rejections, not the certified law X | S(X).
usage: FALCON_PY=... SIGMA_MODE=falcon python3 h_marginal.py n_keys seed"""
import sys, json, math
sys.path.insert(0, "../extract")
_a = sys.argv[:]; sys.argv = sys.argv[:1]
import numpy as np
import extract_bench as eb
from extract_bench import N, Q, ntrugen
K, seed = int(_a[1]), int(_a[2]); rng = np.random.default_rng(seed)
gen = next(x for x in range(2, 100) if pow(x, (Q-1)//2, Q) != 1 and pow(pow(x, (Q-1)//(2*N), Q), N, Q) == Q-1)
w = pow(gen, (Q-1)//(2*N), Q)
roots = [pow(w, 2*i+1, Q) for i in range(N)]
V = np.array([[pow(r, k, Q) for k in range(N)] for r in roots], dtype=np.int64)          # evaluation at the 2N-th roots
Ninv = pow(N, Q-2, Q)
Vi = np.array([[pow(roots[j], Q-1-k, Q) * Ninv % Q for j in range(N)] for k in range(N)], dtype=np.int64)
assert np.array_equal((Vi @ (V[:, :3] % Q)) % Q, np.eye(N, 3, dtype=np.int64))
inv = np.vectorize(lambda x: pow(int(x), Q-2, Q), otypes=[np.int64])
sig = 1.17 * math.sqrt(Q / (2*N)); prop = normfail = invfail = 0; hh = []; hc = []
while len(hh) < K:
    prop += 1
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
    if ntrugen.gs_norm(f, g, Q) > (1.17 ** 2) * Q: normfail += 1; continue
    fh = (V @ np.array(f, dtype=np.int64)) % Q; gh = (V @ np.array(g, dtype=np.int64)) % Q
    if not (np.all(fh != 0) and np.all(gh != 0)): invfail += 1; continue
    h = gh * inv(fh) % Q; hh.append(h); hc.append((Vi @ h) % Q)
def chi2(x, bins):
    c = np.bincount((x.astype(np.int64) * bins // Q).ravel(), minlength=bins).astype(float)
    edges = [-(-b * Q // bins) for b in range(bins + 1)]; e = np.array([edges[b+1] - edges[b] for b in range(bins)]) * x.size / Q
    return float(((c - e) ** 2 / e).sum())
def z(stat, df): return (stat - df) / math.sqrt(2 * df)
hh = np.array(hh); hc = np.array(hc); res = {"keys": K, "seed": seed, "proposals": prop, "norm_rejections": normfail, "invertibility_rejections": invfail}
for name, x in (("ntt_coordinates", hh), ("coefficients", hc)):
    for bins in (16, 256, 4096):
        s = chi2(x, bins); res["%s chi2 %d bins" % (name, bins)] = [s, bins - 1, z(s, bins - 1)]
qr = np.array([[pow(int(v), (Q-1)//2, Q) == 1 for v in row] for row in hh[:min(K, 200)]])
res["ntt_coordinates quadratic residues"] = [int(qr.sum()), int(qr.size), float((qr.sum() - qr.size/2) / math.sqrt(qr.size/4))]
a = hh[:, :-1].astype(float) / Q - 0.5; b = hh[:, 1:].astype(float) / Q - 0.5
res["ntt adjacent-coordinate correlation"] = [float((a*b).mean() * 12), float((a*b).mean() * 12 * math.sqrt(a.size))]
a = hc[:, :-1].astype(float) / Q - 0.5; b = hc[:, 1:].astype(float) / Q - 0.5
res["coefficient adjacent correlation"] = [float((a*b).mean() * 12), float((a*b).mean() * 12 * math.sqrt(a.size))]
json.dump(res, open("h_marginal.json", "w"), indent=1); print(json.dumps(res, indent=1))
