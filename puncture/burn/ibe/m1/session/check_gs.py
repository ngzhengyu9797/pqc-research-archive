#!/usr/bin/env python3
"""compare exp_gs.gs_ratio (float64 FFT) with the archived filter ntrugen.gs_norm(f, g, q) <= 1.17^2 q on fresh proposals
usage: FALCON_PY=/path/to/falcon.py python3 check_gs.py [n=40]"""
import sys, os, json, numpy as np
import cmath
sys.path.insert(0, os.environ["FALCON_PY"]); import fft_constants
if 2048 not in fft_constants.roots_dict:      # the same 2,048 roots extract/n2048.py installs
    fft_constants.roots_dict[2048] = [s * cmath.sqrt(w) for w in fft_constants.roots_dict[1024] for s in (1, -1)]
import ntrugen
from m1common import propose, QS
from exp_gs import gs_ratio
n = int(sys.argv[1]) if len(sys.argv) > 1 else 40; out = {}
for q in QS:
    rng = np.random.default_rng(2026121399); worst = 0.0; agree = 0; mins = []
    for _ in range(n):
        f, g = propose(rng, q); a = gs_ratio(f, g, q); b = ntrugen.gs_norm(f, g, q) / ((1.17 ** 2) * q)
        worst = max(worst, abs(a / b - 1)); agree += (a <= 1) == (b <= 1); mins.append(abs(b - 1))
    out[q] = {"n": n, "decisions agree": agree, "max relative difference": worst, "closest |ratio - 1| seen": min(mins)}
print(json.dumps(out, indent=1))
