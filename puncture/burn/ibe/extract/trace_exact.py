"""Exact samplerz output law at every (mu, sigma) of a recorded trace: saturation mass and ln R_513 against the ideal
at the same inputs, for the pinned code and for the variant that rejects when s >= 64."""
import sys, json
import clamp_check as cc
from samplerz_exact import mp
tr = json.load(open(sys.argv[1])); rows = []
for m, s, _ in tr["calls"]:
    rows.append(cc.analyse(float.fromhex(m) if isinstance(m, str) else m, float.fromhex(s) if isinstance(s, str) else s, (6, 513)))
sat = [r for r in rows if r["saturated_outputs"]]
out = {"trace": sys.argv[1], "calls": len(rows), "calls_with_saturated_outputs": len(sat),
       "sum_saturated_mass_log2": float(mp.log(sum(mp.mpf(2)**r["saturated_mass_log2"] for r in sat if r["saturated_mass_log2"] is not None), 2)) if sat else None,
       "max_saturated_ratio_log2": max([r["max_ratio_log2_on_saturated"] for r in sat] or [0]),
       "sum_lnR_6_actual": sum(r["lnR_6_actual"] for r in rows), "sum_lnR_513_actual": sum(r["lnR_513_actual"] for r in rows),
       "max_lnR_513_reject_variant": max(r["lnR_513_reject_when_s>=64"] for r in rows), "sum_lnR_513_reject_variant": sum(r["lnR_513_reject_when_s>=64"] for r in rows),
       "max_ratio_minus_1_reject_variant": max(r["max_ratio_minus_1_reject_variant"] for r in rows),
       "sigma_range": [min(r["sigma"] for r in rows), max(r["sigma"] for r in rows)]}
print(json.dumps(out, indent=1))
