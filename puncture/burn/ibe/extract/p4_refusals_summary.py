#!/usr/bin/env python3
"""P4: summary of p4_refusals/ against the archived P3 trial (p3_trial/).  usage: python3 p4_refusals_summary.py"""
import json, os, glob, collections
here = os.path.dirname(os.path.abspath(__file__)); Q = 16760833; c = collections.Counter(); sol = []; seeds = 0; arch = 0
for seed in range(2026121601, 2026121900):
    a = json.load(open(os.path.join(here, "p3_trial", "p3_first_q%d_%d.json" % (Q, seed))))["proposal reasons, in order"]; n = a.count("gcd"); arch += n
    p = os.path.join(here, "p4_refusals", "p4_refusals_q%d_%d.json" % (Q, seed))
    if not n: assert not os.path.exists(p); continue
    seeds += 1; rs = json.load(open(p)); assert len(rs) == n and [r["proposal (1-based)"] - 1 for r in rs] == [i for i, x in enumerate(a) if x == "gcd"]
    for r in rs:
        c[r["class"]] += 1
        if r["class"] == "solvable":
            assert r["f G - g F == q (exact integers)"] and r["final residual in [-1/2, 1/2)"]
            sol.append({"seed": seed, "proposal": r["proposal (1-based)"], "a": r["a"], "odd part of gcd": r["odd part of the gcd"], "setup class": r["setup"]["class"],
                        "C3 log2": r["setup"].get("cert", {}).get("centre_bound_log2"), "width relerr log2": r["setup"].get("cert", {}).get("width_relerr_log2")})
res = {"q": Q, "seeds with a solver refusal": seeds, "solver refusals in the archived P3 logs": arch, "classes": dict(c), "solvable": sol,
       "solvable: all certified": all(s["setup class"] == "certified" for s in sol), "solvable: worst C3 log2": max(s["C3 log2"] for s in sol),
       "solvable / (solvable + ok) among proposals that pass norm and invertibility and are solvable": [len(sol), len(sol) + 299]}
json.dump(res, open(os.path.join(here, "p4_refusals_summary.json"), "w"), indent=1); print(json.dumps({k: v for k, v in res.items() if k != "solvable"}, indent=1))
