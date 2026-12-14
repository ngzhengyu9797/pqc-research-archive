#!/usr/bin/env python3
"""N = 2048: k-slot forward failure bounds with SHARED sender coins (r, e1), k = 1 and 4, and the transfer.
Corrects pilot_budget.py at tag ibe-n2048-pilot-p1, which raised the averaged one-slot bound to the fourth power.
Given (r, e1) the k slot keys are independent, so P(all k slots fail) <= E_V[ g(V)^k ], V = |r|^2 + |e1|^2 (rep 1),
g the one-slot bound given V.  du is lossless for these rows (asserted in fail_2048.checks), so w = (r, e1) and
the law of V is exact (4N... 2N coordinates of chi^2).
  Chernoff:   g = C exp(-lam T + lam^2 s2 V / 2)           =>  B_k = C^k e^(-k lam T) M(k a)^(2N), a = s2 lam^2/2,
              M(t) = E exp(t e^2) = (6 + 8 e^t + 2 e^(4t))/16.
  Gaussian tail (comparison lemma of IBE_BURN.md 4c(b), n = 2N): g = C e^J sqrt(s2 V)/(T' sqrt(2 pi)) exp(-T'^2/(2 s2 V)),
              T' = T - |a|_1/2, J = 2N/(24 sigma^2); then either (i) linearise as in fail_mills.py (lam, b), or
              (ii) sum min(1, g(V))^k against the exact law of V (float64 convolution, mass dropped < 1e-180, added back).
rep 2 (config 3): a = w0 +- w1, |a|_2^2 = 2V, |a|_1 <= 2 |w|_1, C = 1024; rep 1: C = 512, |a|_1 <= 2 N * 2 * emax ... = 2N * 2.
CORRECTED in P3 (Astra 6.3; PILOT3_N2048.md 1): for rep 2 the worst case is |w +- J w|_1 <= 4N, not 8N.  J sends the
coefficient pair (x, y) = (w_i, w_(i+N/2)) to (-y, x); the two coordinates of w +- J w on that pair are x -+ y and
y +- x, and |x + y| + |x - y| = 2 max(|x|, |y|) <= 4; there are N pairs.  The P2 version used 2 |w|_1 <= 8N.
Worst-case shift: T' = T - 2N for rep 1 AND rep 2.  V-dependent shift: |a|_1 <= sqrt(2N) |a|_2 (Cauchy-Schwarz), valid for every V.
Transfer: (B_k R^k)^(512/513), ln R per extraction from pilot_budget.json.  float64; not interval arithmetic (interval version: fail_2048_iv.py)."""
import json, os
from math import sqrt, log, exp, pi, e as E_
import numpy as np, fail_2048 as f
N = f.N; ETA = 1.298280334344292; A = 513
here = os.path.dirname(os.path.abspath(__file__)); bud = json.load(open(os.path.join(here, "..", "extract", "pilot_budget.json")))
lM = lambda t: log((6 + 8 * exp(t) + 2 * exp(4 * t)) / 16)
def best(fun, lo, hi): return f.golden(fun, lo, hi)
def row(Q, du, dv, rep, tag, dist):
    Dv, B1, need2 = f.checks(Q, du, dv); T = B1 - 2 - Dv if rep == 1 else need2 - 2 * (2 + Dv); C = 512 * rep
    sig = ETA * 1.17 * sqrt(Q) * (1 + 1e-12); s2 = sig * sig * rep; Tp = T - 2 * N; J = 2 * N / (24 * sig * sig); Vmax = 2 * N * 4
    lr = bud["q = %d" % Q]["ln R_513 per extraction"]; V = np.arange(len(dist), dtype=float); out = {"config": tag, "q": Q, "du": du, "dv": dv, "rep": rep, "T": T, "T'": Tp, "ln R per extraction": lr}
    tr = lambda v, k: (v + k * lr / log(2)) * (A - 1) / A
    for k in (1, 4):
        ch = lambda lam: (k * log(C) - k * lam * T + 2 * N * lM(k * s2 * lam * lam / 2)) / log(2)
        pre = k * (log(C) + J + log(sqrt(s2) / (Tp * sqrt(2 * pi))))
        g1 = lambda lam: (pre + k / 2 * log(Vmax) - k * lam * Tp + 2 * N * lM(k * s2 * lam * lam / 2)) / log(2)
        g2 = lambda lam, b: (pre - k / 2 * log(2 * E_ * b / k) - k * lam * Tp + 2 * N * lM(k * s2 * lam * lam / 2 + b)) / log(2)
        hi = 5e-4 / k; vc = best(ch, 1e-8, hi)[1]; v1 = best(g1, 1e-8, hi)[1]; v2 = min(best(lambda l: g2(l, b), 1e-8, hi)[1] for b in np.geomspace(1e-7, 1e-1, 120))
        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            lg = np.where(V > 0, np.minimum(0.0, log(C) + J + 0.5 * np.log(s2 * np.maximum(V, 1)) - log(Tp * sqrt(2 * pi)) - Tp * Tp / (2 * s2 * np.maximum(V, 1))), 0.0)
            lc = np.where(V > 0, np.minimum(0.0, log(C) - T * T / (2 * s2 * np.maximum(V, 1))), 0.0)
            Vm = np.maximum(V, 1); l1w = np.minimum(np.minimum(Vm, 64 * np.sqrt(Vm)), 2 * N * 2.0)      # |w|_1 <= min(V, sqrt(2N V), 4N): integer entries, Cauchy-Schwarz, |e| <= 2
            Tv = T - (l1w if rep == 1 else np.minimum(np.minimum(2 * l1w, 64 * np.sqrt(2 * Vm)), 4.0 * N)) / 2          # rep 2: |a|_1 <= min(2 |w|_1, sqrt(2N * 2V), 4N)
            lv = np.where(V > 0, np.minimum(0.0, log(C) + J + 0.5 * np.log(s2 * Vm) - np.log(Tv * sqrt(2 * pi)) - Tv * Tv / (2 * s2 * Vm)), 0.0)
        exv = log(float((dist * np.exp(k * lv)).sum()) * (1 + 1e-9) + 1e-180) / log(2)
        Th = T - 2 * N; g2h = lambda lam, b: (k * (log(C) + J + log(sqrt(s2) / (Th * sqrt(2 * pi)))) - k / 2 * log(2 * E_ * b / k) - k * lam * Th + 2 * N * lM(k * s2 * lam * lam / 2 + b)) / log(2)
        vh = min(best(lambda l: g2h(l, b), 1e-8, hi)[1] for b in np.geomspace(1e-7, 1e-1, 120))
        ex = log(float((dist * np.exp(k * lg)).sum()) * (1 + 1e-9) + 1e-180) / log(2); exc = log(float((dist * np.exp(k * lc)).sum()) * (1 + 1e-9) + 1e-180) / log(2)
        out["k=%d" % k] = {"Chernoff, forward / transferred": [vc, tr(vc, k)], "Gaussian tail linearised (sqrt(Vmax), exp trick), forward": [v1, v2], "Gaussian tail linearised, forward / transferred": [min(v1, v2), tr(min(v1, v2), k)],
                           "Gaussian tail, exact law of V, forward / transferred": [ex, tr(ex, k)], "Gaussian tail, exact law of V, V-dependent |a|_1, forward / transferred": [exv, tr(exv, k)],
                           "linearised with T' = T - 2N again (same as the linearised row since P3), forward / transferred": [vh, tr(vh, k)],
                           "Chernoff given V (optimal lam per V), exact law of V, forward / transferred": [exc, tr(exc, k)]}
    return out
if __name__ == "__main__":
    dist = f.lawV(); res = {"rows": [row(16760833, 24, 3, 1, "1", dist), row(16760833, 24, 4, 1, "2", dist), row(8380417, 23, 3, 2, "3", dist)]}
    json.dump(res, open(os.path.join(here, "fail_2048_k.json"), "w"), indent=1); print(json.dumps(res, indent=1))
