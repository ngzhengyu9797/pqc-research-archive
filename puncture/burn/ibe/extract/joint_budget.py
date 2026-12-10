"""One joint per-call quantity: ln R_a( P || D_{Z, mu*, sigma*} ), where P is the exact output law of the pinned
samplerz at binary64 inputs (mu, sigma), with saturated outputs (s >= 64) rejected, and (mu*, sigma*) =
(mu + dc, sigma / (1 + ds)) play the exact-arithmetic centre and width. Compared with the bound
    (a/2) * K * (dc/sigma* + sqrt(2) ds + e_s)^2 .
Exact for the inputs listed; not a bound over all inputs."""
import json, sys
from samplerz_exact import *
A = int(os.environ.get("ORDER", "513"))
def law(mu, sigma):
    s = int(floor(mu)); r = mu - s; dss = 1 / (2 * sigma * sigma); ccs = SIGMIN / sigma; P = {}
    for z0 in range(len(PH)):
        for b in (0, 1):
            z = b + (2 * b - 1) * z0
            x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * sz.INV_2SIGMA2
            k = int(x * sz.ILN2); rr = x - k * sz.LN2
            P[z + s] = PH[z0] * ((sz.approxexp(rr, ccs) - 1) >> k) / 2**65 if k <= 63 else mp.mpf(0)
    t = sum(P.values()); return {z: p / t for z, p in P.items()}
def joint(mu, sigma, dc, ds):
    P = law(mu, sigma); mus = mp.mpf(mu) + dc; sgs = mp.mpf(sigma) / (1 + mp.mpf(ds)); Qd = ideal(mus, sgs, P)
    eps = {z: P[z] / Qd[z] - 1 for z in P}
    lnR = mp.log(sum(P[z]**A / Qd[z]**(A - 1) for z in P if P[z])) / (A - 1)
    return lnR, max(eps.values()), mp.sqrt(sum(Qd[z] * eps[z]**2 for z in P))
rows = []
for sigma in (SIGMIN * (1 + 2**-30), 1.5, 1.7772):
    for mu in (0.0, 0.3, 0.5):
        for lc, ls in ((None, None), (-22, None), (None, -23), (-23, -24), (-22.6, -23.5), (-33.17, -43.67), (-23, -24.0001)):
            for sc, ss in ((1, 1), (-1, 1), (1, -1), (-1, -1)) if lc and ls else ((1, 1), (-1, -1)) if (lc or ls) else ((1, 1),):
                dc = sc * mp.mpf(2)**lc if lc else 0; ds = ss * mp.mpf(2)**ls if ls else 0
                lnR, mx, l2 = joint(mu, sigma, dc, ds)
                form = mp.mpf(A) / 2 * (abs(dc) * (1 + abs(ds)) / sigma + mp.sqrt(2) * abs(ds) + mp.mpf(2)**-44)**2
                rows.append({"sigma": sigma, "mu": mu, "dc": float(dc), "ds": float(ds), "log2_lnR": float(mp.log(lnR, 2)), "log2_formula": float(mp.log(form, 2)),
                             "lnR/formula": float(lnR / form), "max_eps": float(mx), "L2_eps_log2": float(mp.log(l2, 2))})
json.dump({"order": A, "rows": rows}, open("joint_budget.json", "w"), indent=1)
print("max lnR/formula", max(r["lnR/formula"] for r in rows), "over", len(rows))
for r in rows:
    if r["sigma"] < 1.3 and r["mu"] in (0.0, 0.5): print(r)
