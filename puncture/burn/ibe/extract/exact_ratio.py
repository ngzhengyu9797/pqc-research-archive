#!/usr/bin/env python3
"""Exact FFT recursion against the forward law: numerical checks of the identities of IBE_BURN.md 3.11, and the
theta bound.  The proof is in the document; this script checks it on paths and evaluates the constants.

For key `seed` and identities hid(0..n-1): run the E-1/C-1 extractor, replay the exact recursion at PREC bits on
the same integers (ref_compare.Ref, pinned target; by the translation lemma the E-1 run corresponds to z + m),
and check
  (1) sum_i d_i (z_i - mu_i)^2 = ||s||^2          (s the exact integer output)
  (2) sum_i ln d_i = 2 N ln q                     (i over the 2,048 calls; each leaf pivot serves two calls)
  (3) unit-triangularity: perturbing the integer of call j leaves the centres of calls <= j unchanged and
      moves no residual of an earlier call (checked for a few j)
and evaluate the path's log ratio  2N ln theta(0, sigma) - sum_i ln theta(mu_i, tau_i).
Bound: theta(mu, tau) = 1 + 2 sum_{k>=1} exp(-2 pi^2 tau^2 k^2) cos(2 pi k mu)  (Poisson summation).
usage: FALCON_PY=... SIGMA_MODE=falcon python3 exact_ratio.py seed n_ids [prec]"""
import sys, os, json
_a = sys.argv; sys.argv = sys.argv[:1]
import mpmath as mp
import extract_e1 as e1
import ref_compare as rc
from ref_compare import N, Q, eb, hid
M = mp.mpf

def theta_direct(mu, tau):
    mu0 = mp.floor(mu)
    return sum(mp.exp(-(k + mu0 - mu) ** 2 / (2 * tau ** 2)) for k in range(-80, 81)) / (mp.sqrt(2 * mp.pi) * tau)
def theta(mu, tau):
    """Poisson form, 8 terms (remainder below exp(-2 pi^2 tau^2 81))"""
    return 1 + 2 * sum(mp.exp(-2 * mp.pi ** 2 * tau ** 2 * k * k) * mp.cos(2 * mp.pi * k * mu) for k in range(1, 9))
def eps_theta(tau):
    """upper bound on |theta(mu, tau) - 1| for every mu: 2 sum_{k>=1} exp(-2 pi^2 tau^2 k^2) <= 2 x / (1 - x^3), x = exp(-2 pi^2 tau^2)"""
    x = mp.exp(-2 * mp.pi ** 2 * tau ** 2); return 2 * x / (1 - x ** 3)

if __name__ == "__main__":
    seed, nid = int(_a[1]), int(_a[2]); prec = int(_a[3]) if len(_a) > 3 else 300
    key = rc.getkey(seed); st = e1.setup(key, seed); ref = rc.Ref(key, prec); mp.mp.prec = prec
    f, g, F, G = [[int(x) for x in p] for p in key[:4]]
    sig = M(eb.SIGMA); res = {"seed": seed, "prec": prec, "paths": []}
    for i in range(nid):
        c = hid(i); s1, s2, z, u0, u1 = e1.extract(st, c, want_z=True)
        v0 = [-x for x in rc.exmul(c, F)]; v1 = rc.exmul(c, f)
        y = [[z[0][j] + (v0[j] - u0[j]) // Q for j in range(N)], [z[1][j] + (v1[j] - u1[j]) // Q for j in range(N)]]   # z + m
        ylist = [y[k][j] for (k, j) in rc.ORDER]
        log, _, _ = ref.run(c, ylist)                                  # (centre, imag, tau) per call, pinned target
        d = [(sig / t) ** 2 for (_, _, t) in log]
        e = sum(d[k] * (ylist[k] - log[k][0]) ** 2 for k in range(2 * N)); ns = sum(x * x for x in s1) + sum(x * x for x in s2)
        lr = 2 * N * mp.log(theta(M(0), sig)) - sum(mp.log(theta(mu, t)) for (mu, _, t) in log)
        p = {"id": i, "identity 1: |sum d (z-mu)^2 / ||s||^2 - 1| log2": float(mp.log(abs(e / ns - 1) + M(2) ** -(prec + 50), 2)),
             "identity 2: |sum ln d - 2N ln q| log2": float(mp.log(abs(sum(mp.log(x) for x in d) - 2 * N * mp.log(Q)) + M(2) ** -(prec + 50), 2)),
             "path log ratio ln(P_exact / P_forward)": float(lr), "min tau": float(min(t for (_, _, t) in log)), "max imag of centre log2": float(mp.log(max(im for (_, im, _) in log) + M(2) ** -(prec + 50), 2))}
        if i == 0:                                                     # unit-triangular dependence of the centres on the integers
            tri = True
            for j in (0, 1, 7, 1000, 2047):
                y2 = list(ylist); y2[j] += 5; log2, _, _ = ref.run(c, y2)
                tri &= all(abs(log2[k][0] - log[k][0]) < M(2) ** -(prec - 60) for k in range(j + 1))
            p["centres of calls <= j unchanged when integer j changes"] = bool(tri)
        res["paths"].append(p); print(p, file=sys.stderr)
    tau_min = M(eb.SIGMIN) / (1 + M(2) ** -24); ep = eps_theta(tau_min); es = eps_theta(sig)
    # log1p keeps the tiny theta(0, sigma) term; es = 2x/(1-x^3) is an UPPER bound on theta(0, sigma) - 1 (2x alone is a lower bound)
    per = -2 * N * mp.log1p(-ep) + 2 * N * mp.log1p(es); lo = -2 * N * mp.log1p(ep) + 2 * N * mp.log1p(-es)
    c1 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cert_c1_128_128_16.json")))
    assert c1["certified"] and c1["calls_in_pool"] == 131068 * 2 * N
    c1pool = M(c1["pool_lnR_upper_bound"]) * (1 + M(2) ** -50)       # archived endpoint (a binary64), padded
    tot = 131068 * per + c1pool
    def up(x, digits):                                               # decimal string rounded UP
        e = mp.floor(mp.log10(x)); m = mp.ceil(x / M(10) ** (e - digits + 1)); return "%se%d" % (mp.nstr(m, digits + 2).rstrip("0").rstrip("."), int(e) - digits + 1)
    # direct check of the Poisson bound on a grid of centres at tau_min
    worst = max(abs(theta_direct(M(k) / 64, tau_min) - 1) for k in range(65))      # direct sum over integers, not the Poisson form
    res["bound"] = {"tau floor = SIGMIN / (1 + 2^-24)": float(tau_min), "eps = sup |theta(mu, tau) - 1| bound at the floor": float(ep),
                    "direct max |theta - 1| on 65 centres at the floor": float(worst), "theta(0, sigma) - 1 upper bound 2x/(1-x^3), log10": float(mp.log10(es)),
                    "ln ratio per extraction, upper": float(per), "ln ratio per extraction, lower": float(lo),
                    "pool (131,068 extractions), upper": float(131068 * per), "pool, as log2": float(mp.log(131068 * per, 2)),
                    "pool upper, rounded up": up(131068 * per, 5),
                    "C-1 pool ln R_513 (cert_c1_128_128_16.json, full endpoint)": c1["pool_lnR_upper_bound"],
                    "total pool ln R_513 bound, rounded up": up(tot, 7), "multiplier exp(total), rounded up": up(mp.exp(tot), 9),
                    "fraction of 2^-8": float(tot * 256),
                    "log2 of 16 * (exp(total) * 2^-128)^(512/513)": float(mp.log(16 * (mp.exp(tot) * M(2) ** -128) ** (M(512) / 513), 2))}
    print(json.dumps(res, indent=1))
