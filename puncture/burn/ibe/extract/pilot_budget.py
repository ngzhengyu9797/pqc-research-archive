#!/usr/bin/env python3
"""N = 2048 pilot: 4,096-call sampler transfer, pool budget, underflow allowance, transferred failure bounds
(PILOT_N2048.md section 4).  CONDITIONAL on: the per-call certificate of IBE_BURN.md 3.7 (box SIGMIN <= s' <= 1.7773,
|mu' - mu| <= 2^-23, |s'/s - 1| <= 2^-24; N does not enter it), C0-C3 holding for the key, and the proofs of 3.10(a) and
3.11 read with N = 2048 (they use no property of N beyond N being a power of two; that reading has had no reviewer).
mpmath, 60 digits; figures after <= are rounded up."""
import json, os, mpmath as mp
mp.mp.dps = 60; M = mp.mpf
N = 2048; CALLS = 2 * N; POOL = 131072 - 4; PER_CALL = M("4.757092411243042e-12"); SIGMIN = M(1.298280334344292); A = 513
up = lambda x, d=6: mp.nstr(x * (1 + M(10) ** -(d + 2)), d + 1)
tau = SIGMIN / (1 + M(2) ** -24); x = mp.exp(-2 * mp.pi ** 2 * tau ** 2); eps = 2 * x / (1 - x ** 3)
out = {"N": N, "calls per extraction": CALLS, "pool extractions": POOL, "per-call ln R_513 (3.7)": float(PER_CALL), "eps(tau_min)": float(eps)}
for Q in (16760833, 8380417):
    sig = M(1.298280334344292 * 1.17) * mp.sqrt(Q); xs = mp.exp(-2 * mp.pi ** 2 * sig ** 2); es = 2 * xs / (1 - xs ** 3)
    ratio = -CALLS * mp.log1p(-eps) + CALLS * mp.log1p(es)            # 3.11(d): sup ln(exact / forward) per extraction
    per = CALLS * PER_CALL + ratio; pool_s = POOL * CALLS * PER_CALL; pool_r = POOL * ratio; tot = pool_s + pool_r
    r = {"exact vs forward, per extraction": float(ratio), "ln R_513 per extraction": float(per), "pool: sampler": float(pool_s), "pool: exact vs forward": float(pool_r),
         "pool total": float(tot), "share of 2^-8": float(tot * 256), "log2 pool total": float(mp.log(tot, 2)), "pool factor exp(total)": float(mp.exp(tot)),
         "per-call target 2^-8 / (POOL * CALLS)": float(M(2) ** -8 / (POOL * CALLS)), "per-call bound / target": float(PER_CALL / (M(2) ** -8 / (POOL * CALLS)))}
    assert tot < M(2) ** -8
    fb = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fail", "fail_2048.json")))
    # CORRECTED after tag ibe-n2048-pilot-p1 (Astra 6.3): the pinned version also printed "four slots" as (p^4 R^4)^(512/513),
    # the fourth power of the AVERAGED one-slot bound.  The four slots share (r, e1), so that is not a bound; the k-slot
    # bound is E_V[g(V)^k], computed in fail/fail_2048_k.py.  Only the one-slot figure is printed here now.
    r["one-slot failure, log2: forward (Chernoff) -> after transfer (p R)^(512/513)"] = {}
    for row in fb["rows"]:
        if row["q"] != Q: continue
        lp = M(row["eta_1024"]["log2 p_forward (Chernoff, MGF over chi)"]); lr = per / mp.log(2)
        r[list(r)[-1]]["config " + row["config"]] = [float(lp), float((lp + lr) * (A - 1) / A)]
    out["q = %d" % Q] = r
# underflow allowance, eleven merge levels (3.10b with N = 2048): A_k <= sqrt(2) (1 + 2^-49) A_(k-1) + p, A_0 = 0
g = mp.sqrt(2) * (1 + M(2) ** -49); s11 = sum(g ** j for j in range(11)); s10 = sum(g ** j for j in range(10)); p = M(2) ** -1011
assert s10 < 75 and s11 < 107 and 107 * p * M("1.01") < M(2) ** -1004 and 107 * p < M(2) ** -1000
out["underflow"] = {"sum over ten levels (N = 1024)": float(s10), "sum over eleven levels (N = 2048)": float(s11), "107 p log2": float(mp.log(107 * p, 2)), "allowance ETA log2": -1000}
# offline capacity (correction to F1, after Astra 6.3): S slots, each honest message spends 4 slots; slots modelled as independent uniform
for S, m in ((131072, 32768), (131072, 8192), (131072, 16384), (65536, 16384)):
    spent = 1 - (1 - M(4) / S) ** m
    out["capacity S = %d after %d honest messages" % (S, m)] = {"expected fraction of slots spent": float(spent), "P(next message finds all four spent)": float(spent ** 4), "P(next message finds at least one spent)": float(1 - (1 - spent) ** 4)}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pilot_budget.json"), "w"), indent=1)
