"""Tail saturation in the pinned berexp (s = min(s, 63)): exact mass and likelihood ratio of the affected outputs,
and Renyi divergence of the code's exact output law with and without those outputs."""
import sys, json, os, random
import samplerz_exact as se
from samplerz_exact import *
def analyse(mu, sigma, orders):
    s = int(floor(mu)); r = mu - s; dss = 1 / (2 * sigma * sigma); ccs = SIGMIN / sigma
    P = {}; sat = set()
    for z0 in range(len(PH)):
        for b in (0, 1):
            z = b + (2 * b - 1) * z0
            x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * sz.INV_2SIGMA2
            k = int(x * sz.ILN2); rr = x - k * sz.LN2
            if k > 63: sat.add(z + s)
            P[z + s] = PH[z0] * ((sz.approxexp(rr, ccs) - 1) >> min(k, 63)) / 2**65
    t = sum(P.values()); Qd = ideal(mu, sigma, P)
    out = {"mu": mu, "sigma": sigma, "saturated_outputs": len(sat),
           "saturated_mass_log2": float(mp.log(sum(P[z] for z in sat) / t, 2)) if sat and sum(P[z] for z in sat) else None,
           "max_ratio_log2_on_saturated": float(max([mp.log(P[z] / t / Qd[z], 2) for z in sat if P[z]] or [0]))}
    P2 = {z: (0 if z in sat else p) for z, p in P.items()}; t2 = sum(P2.values())
    for a in orders:
        out[f"lnR_{a}_actual"] = float(mp.log(sum((p / t)**a / Qd[z]**(a - 1) for z, p in P.items() if p)) / (a - 1))
        out[f"lnR_{a}_reject_when_s>=64"] = float(mp.log(sum((p / t2)**a / Qd[z]**(a - 1) for z, p in P2.items() if p)) / (a - 1))
    out["max_ratio_minus_1_reject_variant"] = float(max(p / t2 / Qd[z] for z, p in P2.items()) - 1)
    return out
if __name__ == "__main__":
    orders = (2, 4, 6, 8, 16, 64, 256, 512)
    rows = [analyse(m, sg, orders) for sg in (SIGMIN * (1 + 2**-40), 1.3, 1.315, 1.35, 1.4, 1.5, 1.7772) for m in (0.0, 0.25, 0.5, 0.75, 1 - 2**-20)]
    json.dump(rows, open("clamp_check.json", "w"), indent=1)
    for r in rows:
        print("%.4f %.2f sat=%d mass=%s ratio=2^%.1f" % (r["sigma"], r["mu"], r["saturated_outputs"], r["saturated_mass_log2"], r["max_ratio_log2_on_saturated"]),
              " ".join("%d:%.2e/%.2e" % (a, r[f"lnR_{a}_actual"], r[f"lnR_{a}_reject_when_s>=64"]) for a in orders), "maxexc=%.2e" % r["max_ratio_minus_1_reject_variant"])
