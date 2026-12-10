#!/usr/bin/env python3
"""Checks of the sampler hypotheses on the benchmark key (not a proof of anything):
 (1) leaf widths sigma_j = sigma / ||b~_j|| of the Falcon tree against the smoothing bound and the base sampler range;
 (2) absolute error of the double-precision target t = (point * G / q, -point * F / q) against exact integer arithmetic;
 (3) Gram-Schmidt norm of the key against 1.17 sqrt(q).
Usage: FALCON_PY=... [SIGMA_MODE=falcon] python3 precision_check.py key.pickle"""
import sys, os, pickle, json
from fractions import Fraction
import numpy as np
sys.argv_saved = sys.argv; sys.argv = sys.argv[:1]
import extract_bench as eb
from extract_bench import *
from math import sqrt
f, g, F, G, h = pickle.load(open(sys.argv_saved[1], "rb"))
B0 = [[g, [-x for x in f]], [G, [-x for x in F]]]
B0_fft = [[fft(e) for e in row] for row in B0]
T = ffldl_fft([[fft(e) for e in row] for row in gram(B0)])
leaves = []
def walk(t):
    if len(t) == 3: walk(t[1]); walk(t[2])
    else: leaves.append(t[0].real)
walk(T)
gs = np.sqrt(np.array(leaves, dtype=float))          # ||b~_j|| in the tree's ordering
res = {"mode": eb.MODE, "sigma": eb.SIGMA, "smoothing_bound_eta": eb.SIGMIN, "leaves": len(leaves),
       "gs_max_over_1.17sqrtq": float(gs.max() / (1.17*sqrt(Q))), "gs_min_over_sqrtq_div_1.17": float(gs.min() / (sqrt(Q)/1.17)),
       "leaf_sigma_min": float(eb.SIGMA / gs.max()), "leaf_sigma_max": float(eb.SIGMA / gs.min()),
       "base_sampler_sigma_max": eb._sz.MAX_SIGMA}
res["leaf_sigma_min_ge_eta"] = bool(res["leaf_sigma_min"] >= eb.SIGMIN)
res["leaf_sigma_max_le_base"] = bool(res["leaf_sigma_max"] <= eb._sz.MAX_SIGMA)
# (2) target error
def exmul(a, b):
    r = [0]*(2*N)
    a = np.array(a, dtype=object)
    for i, bi in enumerate(b):
        if bi: r[i:i+N] = list(np.array(r[i:i+N], dtype=object) + a*bi)
    return [r[i] - r[i+N] for i in range(N)]
errs = []
[[a, b], [c, d]] = B0_fft
for i in range(8):
    p = hid(i); pf = fft(p)
    t0 = ifft([(pf[k]*d[k])/Q for k in range(N)]); t1 = ifft([(-pf[k]*b[k])/Q for k in range(N)])
    e0 = exmul(p, B0[1][1]); e1 = exmul(p, B0[0][1])
    for k in range(N):
        errs.append(abs(Fraction(t0[k].real if isinstance(t0[k], complex) else t0[k]) - Fraction(e0[k], Q)))
        errs.append(abs(Fraction(t1[k].real if isinstance(t1[k], complex) else t1[k]) + Fraction(e1[k], Q)))
from math import log2
res["target_abs_error_log2_max"] = log2(float(max(errs))); res["target_abs_error_log2_mean"] = log2(float(sum(errs)/len(errs)))
res["targets_checked"] = len(errs)
print(json.dumps(res, indent=1))
