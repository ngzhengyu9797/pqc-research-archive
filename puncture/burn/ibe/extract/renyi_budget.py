#!/usr/bin/env python3
"""ln R_a( D_{Z, mu+d, sigma(1+delta)} || D_{Z, mu, sigma} ) computed directly (a = 513), worst case over a grid of
mu in [0,1) and signs, against the continuous-Gaussian first-order forms a d^2 / (2 sigma^2) and a delta^2.
Numerical table for a per-call error budget; not a proof of a uniform bound."""
import mpmath as mp, json
mp.mp.prec = 600
A = 513
def D(mu, s):
    w = {z: mp.exp(-(z - mu)**2 / (2 * s * s)) for z in range(-60, 62)}; t = sum(w.values())
    return {z: v / t for z, v in w.items()}
def lnR(mu, s, d, de):
    P = D(mu + d, s * (1 + de)); Qd = D(mu, s)
    return mp.log(sum(P[z]**A / Qd[z]**(A - 1) for z in P)) / (A - 1)
rows = []
for s in (1.2982803343442920, 1.5, 1.8205):
    for ld, lde in ((-30, None), (-36, None), (-22, None), (None, -30), (None, -40), (None, -22), (-36, -40)):
        d = mp.mpf(2)**ld if ld is not None else 0; de = mp.mpf(2)**lde if lde is not None else 0
        worst = max(lnR(mp.mpf(k) / 16, mp.mpf(s), sd * d, sw * de) for k in range(16) for sd in (1, -1) for sw in (1, -1))
        first = A * d * d / (2 * mp.mpf(s)**2) + A * de * de
        rows.append({"sigma": s, "log2_d": ld, "log2_delta": lde, "log2_lnR": float(mp.log(worst, 2)), "log2_first_order": float(mp.log(first, 2))})
        print(rows[-1], flush=True)
json.dump(rows, open("renyi_budget.json", "w"), indent=1)
