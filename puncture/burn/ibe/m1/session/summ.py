#!/usr/bin/env python3
"""summarise out/gs/*.json.gz (exp_gs.py) per modulus; never pools moduli.  usage: python3 summ.py > out/gs_summary.json"""
import json, gzip, glob, sys
from math import sqrt
from collections import Counter
from scipy.stats import beta
def cp(k, n, a=0.05):
    """exact (Clopper-Pearson) 95% interval"""
    return [0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))]
def prop(k, n): return {"k": k, "n": n, "p": k / n if n else None, "95% CP": cp(k, n) if n else None}
out = {}
for q in (16760833, 8380417):
    files = sorted(glob.glob("out/gs/gs_q%d_*.json.gz" % q)); recs = []; seeds = []; per_seed = []
    for fn in files:
        d = json.load(gzip.open(fn)); seeds.append(d["seed"]); recs += d["records"]
        per_seed.append({"seed": d["seed"], "proposals": d["proposals"], "norm passes": d["norm passes"], "seconds": d["seconds"]})
    if not recs: continue
    def T(c): return c & 32 and not c & 64 and not (c & 2 and c & 4) and not c & 24 and not c & 128
    def units(c): return not c & 24
    def imp2(c): return bool(c & 2 and c & 4)
    def solv(c): return units(c) and not imp2(c) and not c & 64 and not c & 128
    res = {"seeds": seeds, "streams": per_seed, "proposals": len(recs)}
    for name, sel in (("pre-filter (all proposals)", lambda c: True), ("post-filter (norm pass)", lambda c: c & 1), ("norm fail", lambda c: not c & 1)):
        cs = [r[0] for r in recs if sel(r[0])]; n = len(cs)
        nT = sum(1 for c in cs if T(c)); nS = sum(1 for c in cs if solv(c)); nU = sum(1 for c in cs if units(c))
        ret = sum(1 for c in cs if units(c) and not c & 32)
        res[name] = {"n": n, "T: q-units, solvable, refused": prop(nT, n), "T given q-units and solvable": prop(nT, nS),
                     "T per returned (q-units, gcd = 1)": {"T": nT, "returned": ret, "ratio": nT / ret if ret else None},
                     "f(1), g(1) both even": prop(sum(1 for c in cs if imp2(c)), n),
                     "f(1) even": prop(sum(1 for c in cs if c & 2), n), "g(1) even": prop(sum(1 for c in cs if c & 4), n),
                     "f not q-unit": prop(sum(1 for c in cs if c & 8), n), "g not q-unit": prop(sum(1 for c in cs if c & 16), n),
                     "refused (gcd != 1)": prop(sum(1 for c in cs if c & 32), n),
                     "common odd prime ideal": prop(sum(1 for c in cs if c & 64), n),
                     "unresolved gcd factor": sum(1 for c in cs if c & 128)}
    # 12289 | gcd among T cases, shift statistics, pre and post
    for name, sel in (("pre", lambda c: True), ("post", lambda c: c & 1)):
        Ts = [r for r in recs if sel(r[0]) and T(r[0])]
        pc = Counter(p for r in Ts for p in r[2]["odd primes of gcd"])
        sh = Counter(); first = Counter()
        for r in Ts:
            ok = r[2]["shift ok"]; order = ["1", "-1", "2", "-2", "3", "-3", "4", "-4"]
            good = [a for a in order if ok[a]]; first[good[0] if good else "none of +-1..+-4"] += 1
            for a in order: sh[a] += ok[a]
        res["T cases, " + name] = {"n": len(Ts), "primes of the gcd (top)": pc.most_common(8), "first good shift in order 1,-1,2,-2,..": dict(first),
                                   "shift a alone good": dict(sh), "a = 1 or -1 good": sum(1 for r in Ts if r[2]["shift ok"]["1"] or r[2]["shift ok"]["-1"]),
                                   "swap: g + a f, a = 1 or -1 good": sum(1 for r in Ts if r[2]["swap ok"]["1"] or r[2]["swap ok"]["-1"])}
    res["margins within 1e-9 of the threshold"] = sum(1 for r in recs if abs(r[1] - 1) < 1e-9)
    res["closest margin"] = min(abs(r[1] - 1) for r in recs)
    # covariance tables: pass x both-even, pass x T
    n = len(recs); a = sum(1 for r in recs if r[0] & 1)
    for nm, ev in (("both even", imp2), ("f(1) even", lambda c: bool(c & 2)), ("T", T), ("refused", lambda c: bool(c & 32))):
        b = sum(1 for r in recs if ev(r[0])); ab = sum(1 for r in recs if r[0] & 1 and ev(r[0]))
        cov = ab / n - (a / n) * (b / n); se = sqrt((a / n) * (1 - a / n) * (b / n) * (1 - b / n) / n)
        res["pass x " + nm] = {"pass": a, "event": b, "both": ab, "n": n, "P(event | pass)": ab / a, "P(event | fail)": (b - ab) / (n - a),
                               "covariance": cov, "its standard error under independence": se, "z": cov / se if se else None}
    out[q] = res
print(json.dumps(out, indent=1))
