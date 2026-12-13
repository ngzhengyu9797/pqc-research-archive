#!/usr/bin/env python3
"""Acceptance rate of keygen's norm test (binary64 gs_norm <= 1.17^2 q) at N = 2048 against N = 1024, same proposal law.
usage: FALCON_PY=... python3 gs_accept_2048.py N Q proposals seed"""
import sys, os, cmath, json, time
from math import sqrt
sys.path.insert(0, os.environ["FALCON_PY"])
import fft_constants
fft_constants.roots_dict[2048] = [s * cmath.sqrt(w) for w in fft_constants.roots_dict[1024] for s in (1, -1)]
import numpy as np, ntrugen
N, Q, P, seed = (int(x) for x in sys.argv[1:5]); rng = np.random.default_rng(seed); sig = 1.17 * sqrt(Q / (2 * N)); v = []; t = time.perf_counter()
for _ in range(P):
    f = [int(x) for x in np.rint(rng.normal(0, sig, N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, N))]
    v.append(ntrugen.gs_norm(f, g, Q) / (1.17 ** 2 * Q))
v = np.array(v); acc = int((v <= 1).sum())
print(json.dumps({"N": N, "q": Q, "proposals": P, "accepted": acc, "rate": acc / P, "s_per_proposal": (time.perf_counter() - t) / P,
                  "ratio_quantiles_min_5_50_95": [float(v.min())] + [float(np.quantile(v, x)) for x in (0.05, 0.5, 0.95)]}))
