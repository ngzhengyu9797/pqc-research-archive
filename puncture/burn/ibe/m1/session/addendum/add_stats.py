#!/usr/bin/env python3
"""M1 addendum, points 3-5: symmetric diagnostics for the 12289 tables and the stopping-rule qualification.
Reads only ../out/supp_12289.jsonl and ../out/gs_summary.json (neither is modified).  Moduli are never pooled.
Everything here was added after the freeze and after seeing the data: descriptive, not a predeclared analysis.
My own implementation; statistics_check.py of Astra's follow-up bundle was read first, so this is a re-derivation, not blind.
usage: python3 add_stats.py > out/add_stats.json"""
import json
from math import sqrt, erfc, comb, lgamma, log, exp
from itertools import product
from scipy.stats import beta, chi2, nbinom
def p2(z): return erfc(abs(z) / sqrt(2))
def cp(k, n, h): return [0.0 if k == 0 else float(beta.ppf(h, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(1 - h, k + 1, n - k))]
def binom_two_sided(k, n):
    """exact two-sided test of p = 1/2: sum of the probabilities not larger than that of k"""
    lp = lambda j: lgamma(n + 1) - lgamma(j + 1) - lgamma(n - j + 1) - n * log(2)
    t = lp(k); return min(1.0, sum(exp(lp(j)) for j in range(n + 1) if lp(j) <= t + 1e-12))
def two_prop(k1, n1, k0, n0):
    p = (k1 + k0) / (n1 + n0); z = (k1 / n1 - k0 / n0) / sqrt(p * (1 - p) * (1 / n1 + 1 / n0)); return z, p2(z)
gs = json.load(open("../out/gs_summary.json")); supp = [json.loads(l) for l in open("../out/supp_12289.jsonl")]
KEY = "counts[pass][12289|n(f)][12289|n(g)]"; out = {}
for q in ("16760833", "8380417"):
    recs = sorted((r for r in supp if r["q"] == int(q)), key=lambda r: r["seed"]); g = gs[q]
    assert [r["seed"] for r in recs] == sorted(g["seeds"]) and len(recs) == 8
    t = [[[sum(r[KEY][a][b][c] for r in recs) for c in (0, 1)] for b in (0, 1)] for a in (0, 1)]     # t[pass][f][g]
    k = sum(map(sum, t[1])); v = sum(map(sum, t[0])); assert k == 40000 and k + v == g["proposals"]
    assert all(sum(map(sum, r[KEY][1])) == 5000 for r in recs)          # each stream stopped at its 5000th norm pass
    res = {"table [fail, pass][12289|n(f)][12289|n(g)]": t, "norm passes k (fixed by design)": k, "norm failures v (random)": v}
    # --- the three marginal comparisons already in ../out/supp_12289_summary.json, with p-values
    ev = {"12289 | n(f)": lambda a: t[a][1][0] + t[a][1][1], "12289 | n(g)": lambda a: t[a][0][1] + t[a][1][1], "both": lambda a: t[a][1][1]}
    res["pass vs fail, two-proportion z"] = {}
    for nm, fn in ev.items():
        z, p = two_prop(fn(1), k, fn(0), v)
        res["pass vs fail, two-proportion z"][nm] = {"pass": [fn(1), k], "fail": [fn(0), v], "z": z, "two-sided p": p, "Bonferroni x6 (3 events x 2 moduli)": min(1, 6 * p)}
    # --- symmetric diagnostics (the proposal law and the filter are symmetric under f <-> g)
    fo, go = t[1][1][0], t[1][0][1]
    res["label symmetry among norm passes (discordant pairs)"] = {"f only": fo, "g only": go, "exact two-sided binomial p": binom_two_sided(go, fo + go)}
    ffo, fgo = t[0][1][0], t[0][0][1]
    res["label symmetry among norm failures (discordant pairs)"] = {"f only": ffo, "g only": fgo, "exact two-sided binomial p": binom_two_sided(fgo, ffo + fgo)}
    def score(a):                                                       # score (I_f + I_g)/2 per proposal: mean and sample variance
        n = sum(map(sum, t[a])); c = [t[a][0][0], t[a][0][1] + t[a][1][0], t[a][1][1]]
        m = (0.5 * c[1] + c[2]) / n; var = (0.25 * c[1] + c[2] - n * m * m) / (n - 1); return n, c, m, var
    n1, c1, m1, v1 = score(1); n0, c0, m0, v0 = score(0); se = sqrt(v1 / n1 + v0 / n0); d = m1 - m0
    res["symmetric score (I_f + I_g)/2, pass vs fail"] = {"mean pass": m1, "mean fail": m0, "difference": d, "z (unpooled variance)": d / se, "two-sided p": p2(d / se),
                                                          "descriptive 95% interval for the difference": [d - 1.96 * se, d + 1.96 * se]}
    tot = [c1[i] + c0[i] for i in range(3)]; n = n1 + n0
    x2 = sum((c[i] - nn * tot[i] / n) ** 2 / (nn * tot[i] / n) for c, nn in ((c1, n1), (c0, n0)) for i in range(3))
    res["0 / 1 / 2 hits, pass vs fail, Pearson chi-square (2 df)"] = {"pass": c1, "fail": c0, "chi2": x2, "p": float(chi2.sf(x2, 2))}
    # per-stream view of the flagged comparison (8 streams, sign and size of pass - fail for g and for f)
    ps = []
    for r in recs:
        c = r[KEY]; kk = sum(map(sum, c[1])); vv = sum(map(sum, c[0]))
        zg, _ = two_prop(c[1][0][1] + c[1][1][1], kk, c[0][0][1] + c[0][1][1], vv); zf, _ = two_prop(c[1][1][0] + c[1][1][1], kk, c[0][1][0] + c[0][1][1], vv)
        ps.append({"seed": r["seed"], "z for 12289 | n(g)": zg, "z for 12289 | n(f)": zf})
    res["per stream"] = ps; res["streams with positive z for g"] = sum(1 for s in ps if s["z for 12289 | n(g)"] > 0)
    # --- stopping rule.  Each stream stops at its 5000th pass; pooled: k = 40000 fixed, v ~ negative binomial(k, pi).
    law = "T: q-units, solvable, refused"
    kp = g["post-filter (norm pass)"][law]["k"]; kf = g["norm fail"][law]["k"]; assert g["pre-filter (all proposals)"][law]["k"] == kp + kf
    h = 0.05 / 6
    pi = [float(beta.ppf(h, k, v + 1)), float(beta.ppf(1 - h, k, v))]
    # check of the inversion: P(V <= v | pi_lo) = h and P(V >= v | pi_hi) = h for the negative binomial number of failures
    chk = [float(nbinom.cdf(v, k, pi[0])), float(nbinom.sf(v - 1, k, pi[1]))]
    P = cp(kp, k, h); F = cp(kf, v, h); corners = [a * b + (1 - a) * c for a, b, c in product(pi, P, F)]
    r = (kp + kf) / (k + v)
    res["stopping rule"] = {
        "T among passes": [kp, k], "T among failures": [kf, v], "pooled estimate (kp+kf)/(k+v)": r,
        "pass probability, negative-binomial inversion, tail 0.05/6 each": pi, "inversion check (both should equal 0.05/6 = %.6g)" % h: chk,
        "T | pass, Clopper-Pearson, tail 0.05/6": P, "T | fail, Clopper-Pearson given v, tail 0.05/6": F,
        "conservative 95% interval for pi t1 + (1 - pi) t0, per modulus (8 corners, union bound)": [min(corners), max(corners)],
        "frozen fixed-n Clopper-Pearson for the same quantity (gs_summary.json)": g["pre-filter (all proposals)"][law]["95% CP"],
        "T | pass, ordinary 95% Clopper-Pearson (valid: k fixed)": cp(kp, k, 0.025),
        "relative sd of the total count k + v under the stopping rule, sqrt((1-pi)/k)": sqrt((1 - k / (k + v)) / k)}
    out[q] = res
print(json.dumps(out, indent=1))
