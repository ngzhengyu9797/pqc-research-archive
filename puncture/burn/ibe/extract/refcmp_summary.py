#!/usr/bin/env python3
"""Summarise refcmp/refcmp_seed*.json (largest observed values per master key and overall)."""
import json, glob, math, sys
D = sys.argv[1] if len(sys.argv) > 1 else "refcmp"
rows = []; tot = 0
for p in sorted(glob.glob(D + "/refcmp_seed[0-9]*[0-9].json")):
    d = json.load(open(p)); I = d["ids"]; tot += sum(i["calls"] for i in I)
    w = max(I, key=lambda i: i["centre_err_log2_max"])
    rows.append({"seed": d["seed"], "keygen_tries": d["keygen_tries"], "identities": len(I),
        "centre_err_log2_max": w["centre_err_log2_max"], "worst_identity": w["identity"],
        "centre_err_log2_mean": math.log2(sum(2**i["centre_err_log2_mean"] for i in I) / len(I)),
        "centre_abs_max": max(i["centre_abs_max"] for i in I),
        "width_relerr_log2_max": max(i["width_relerr_log2_max"] for i in I),
        "margin_sigma_minus_sigmin_min": min(i["margin_sigma_minus_sigmin"] for i in I),
        "margin_maxsigma_minus_sigma_min": min(i["margin_maxsigma_minus_sigma"] for i in I),
        "prerounding_err_log2_max": max(i["prerounding_err_log2_max"] for i in I),
        "prerounding_margin_to_half_min": min(i["prerounding_b64_margin_to_half_min"] for i in I),
        "all_rounded_preimages_equal_rounded_reference": all(i.get("rounded_preimage_equals_rounded_reference", i.get("rounded_preimage_equals_exact")) for i in I),
        "all_rounded_preimages_equal_exact_integer_zB": all(i["rounded_preimage_equals_exact_integer_zB"] for i in I) if "rounded_preimage_equals_exact_integer_zB" in I[0] else None,
        "worst_call_centre": w.get("centre_ref_at_worst_call"), "worst_call_centre_relerr_log2": w.get("centre_relerr_log2_at_worst_call"),
        "all_preimage_relations_hold": all(i["preimage_relation_holds"] for i in I)})
out = {"prec": 200, "samplerz_calls_compared": tot, "per_key": rows,
       "overall": {k: (max if "err" in k else min)(r[k] for r in rows) for k in rows[0] if "log2_max" in k or "margin" in k}}
json.dump(out, open(D + "/summary.json", "w"), indent=1); print(json.dumps(out, indent=1))
