#!/usr/bin/env python3
"""Distribution of gs_norm / (1.17^2 q) over the benchmark generator's (f, g) proposals (extract_bench.keygen's
first step, pinned ntrugen.gs_norm), to estimate what a tightened acceptance threshold 1.17^2 q (1 - eta) removes.
Invertibility and NTRU-solve rejections are not applied (they do not depend on the threshold).
usage: FALCON_PY=... python3 gsnorm_margin.py [n] [seed]"""
import sys, os, json
from math import sqrt
import numpy as np
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import ntrugen
N, Q = 1024, 8380417
n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
rng = np.random.default_rng(seed); sig = 1.17 * sqrt(Q / (2 * N)); thr = 1.17**2 * Q; v = []
for _ in range(n):
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
    v.append(ntrugen.gs_norm(f, g, Q) / thr)
v = np.array(v); acc = v[v <= 1]
out = {"proposals": n, "accepted_by_norm_test": int(len(acc)), "accept_rate": len(acc) / n,
       "ratio_quantiles_all": {str(p): float(np.quantile(v, p)) for p in (0.01, 0.1, 0.5, 0.9, 0.99)}}
for w in (0.05, 0.02, 0.01):
    k = int(((acc > 1 - w) & (acc <= 1)).sum())
    out[f"accepted_within_{w}_of_threshold"] = k
    out[f"est_removed_fraction_at_eta_2^-21_from_window_{w}"] = (k / len(acc)) * (2.0**-21 / w) if len(acc) else None
out["closest_accepted_ratio"] = float(acc.max()) if len(acc) else None
print(json.dumps(out, indent=1))
