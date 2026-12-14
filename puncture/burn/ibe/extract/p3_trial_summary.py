#!/usr/bin/env python3
"""P3: summary of the 299-seed first-setup trial (p3_trial/p3_first_q16760833_<seed>.json, seeds 2026121601..2026121899)."""
import json, glob, collections, os
here = os.path.dirname(os.path.abspath(__file__)); seeds = list(range(2026121601, 2026121900))
R = [json.load(open(os.path.join(here, "p3_trial", "p3_first_q16760833_%d.json" % s))) for s in seeds]      # fails if any seed is missing
assert all(r["q"] == 16760833 and r["seed"] == s for r, s in zip(R, seeds))
cls = collections.Counter(r["first setup outcome"]["class"] for r in R)
cert = [r for r in R if r["first setup outcome"]["class"] == "certified"]
cb = sorted((r["first setup outcome"]["cert"]["centre_bound_log2"], r["seed"]) for r in cert)
wr = sorted((r["first setup outcome"]["cert"]["width_relerr_log2"], r["seed"]) for r in cert)
n = len(R); k = n - len(cert)
def cp_upper(k, n, a=0.05):                                    # one-sided Clopper-Pearson upper limit, by bisection on the binomial cdf
    from math import comb
    lo, hi = 0.0, 1.0
    for _ in range(200):
        p = (lo + hi) / 2; c = sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
        lo, hi = (p, hi) if c > a else (lo, p)
    return hi
out = {"seeds": [seeds[0], seeds[-1]], "candidates reaching setup": n, "first setup outcome, by class": dict(cls),
       "not certified (seed, record)": [(r["seed"], r["first setup outcome"]) for r in R if r["first setup outcome"]["class"] != "certified"],
       "one-sided 95% Clopper-Pearson upper limit on the first-setup non-certification rate": cp_upper(k, n),
       "proposals": sum(r["proposals"] for r in R), "proposal outcomes": dict(collections.Counter(x for r in R for x in r["proposal reasons, in order"])),
       "C3 centre bound log2: worst five (value, seed)": cb[-5:][::-1], "C3 centre bound log2: best": cb[0], "C3 bound within 1 bit of -23": sum(1 for v, _ in cb if v > -24),
       "width relerr log2: worst (value, seed)": wr[-1],
       "exact preimage checks on certified keys (4 identities each): all pass": all(r["extract"]["preimage_relation_all (exact integers)"] for r in cert),
       "keygen_s total / setup_s total": [sum(r["keygen_s"] for r in R), sum(r["first setup outcome"].get("setup_s", 0) for r in R)]}
json.dump(out, open(os.path.join(here, "p3_trial_summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
