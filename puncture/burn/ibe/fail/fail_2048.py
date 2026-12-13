#!/usr/bin/env python3
"""Forward-law honest decoding-failure bounds for three N = 2048 screening configurations (FEASIBILITY_N2048.md).
Same method as fail_bound.py (IBE_BURN.md 4b): exhaustive decoder/compression checks in exact integers, then a
Chernoff bound; final numbers in float64.  FORWARD LAW ONLY: no E-1/C-1 certificate and no Renyi transfer exists
at N = 2048, and the sampler width is an ASSUMED scaling (two variants printed):
  sigma = eta * 1.17 * sqrt(q),  eta = 1.298280334344292 (the N = 1024 value, as Astra 6.3 assumed)
                                 eta = (1/pi) sqrt(ln(4 N (1 + 2^36)) / 2) at N = 2048 (the same Falcon formula)."""
import json, sys
from math import sqrt, log, exp, comb, pi
import numpy as np
N = 2048; CBD2 = {k - 2: comb(4, k) / 16 for k in range(5)}
ETA = {"eta_1024": 1.298280334344292, "eta_2048": (1 / pi) * sqrt(log(4 * N * (1 + 2.0 ** 36)) / 2)}

def checks(Q, du, dv):
    M = (Q + 1) // 2; y = np.arange(Q, dtype=np.int64)
    comp = lambda x, d: ((x << d) + Q // 2) // Q % (1 << d)
    decomp = lambda z, d: (z * Q + (1 << (d - 1))) >> d
    assert (decomp(comp(y, du), du) == y).all(), "u round trip not exact"
    z = (decomp(comp(y, dv), dv) - y) % Q; Dv = int(np.abs(np.where(z > Q // 2, z - Q, z)).max())
    n = np.arange(-(Q // 2), Q // 2 + 1, dtype=np.int64); ok = np.ones(len(n), bool)
    for m in (0, 1): ok &= ((((n + m * M) % Q + Q // 4) % Q) // M == m)
    B1 = int(np.abs(n[~ok]).min()) - 1                         # rep 1: decoder correct whenever |noise| <= B1
    # rep 2 decoder: y_t = circular distance of w_t from 0, bit = 1 iff y_0 + y_1 >= THR2
    THR2 = (Q - 1) // 2
    # m = 0: wrong iff y_0 + y_1 >= THR2 and y_t <= |n_t|;  m = 1: wrong iff y_0 + y_1 < THR2 and y_t >= (Q-1)/2 - |n_t|
    need2 = min(THR2, 2 * ((Q - 1) // 2) - THR2 + 1)           # failure implies |n_0| + |n_1| >= need2
    cd = np.minimum(y, Q - y)                                  # exhaustive check of the two implications on y_t
    assert (cd <= (Q - 1) // 2).all() and (np.minimum((y + M) % Q, Q - (y + M) % Q) >= (Q - 1) // 2 - cd).all()
    return Dv, B1, need2

def golden(fun, lo, hi, it=200):
    g = (sqrt(5) - 1) / 2; a, b = lo, hi; c = b - g * (b - a); d = a + g * (b - a); fc, fd = fun(c), fun(d)
    for _ in range(it):
        if fc < fd: b, d, fd = d, c, fc; c = b - g * (b - a); fc = fun(c)
        else: a, c, fc = c, d, fd; d = a + g * (b - a); fd = fun(d)
    return (c, fc) if fc < fd else (d, fd)

def lawV():
    """exact law of V = |r|^2 + |e1|^2 (2N coordinates of chi)"""
    base = np.zeros(5); 
    for e, p in CBD2.items(): base[e * e] += p
    dist = np.array([1.0]); pw = base; n = 2 * N
    while n:                                   # entries below 1e-200 are zeroed (denormals are slow); total mass dropped < 1e-180,
        if n & 1: dist = np.convolve(dist, pw); dist[dist < 1e-200] = 0     # added back as a failure probability in row()
        n >>= 1
        if n: pw = np.convolve(pw, pw); pw[pw < 1e-200] = 0
    return dist

def row(Q, du, dv, rep, tag):
    Dv, B1, need2 = checks(Q, du, dv); out = {"config": tag, "N": N, "q": Q, "du": du, "dv": dv, "rep": rep, "max |delta_v|": Dv,
        "ciphertext_bytes": (N * du + 4 * 256 * rep * dv) // 8 + 32, "public_key_bytes": N * Q.bit_length() // 8}
    # rep 1: a wrong bit implies |X| > T, X = one coefficient of r s1 - e1 s2 = <s, w>, |w|^2 = V; union over 256 bits, 2 signs.
    # rep 2: a wrong bit implies |X_0| + |X_1| >= T, i.e. |X_0 + X_1| >= T or |X_0 - X_1| >= T; X_0 +- X_1 = <s, w_0 +- w_1>,
    #        w_1 = J w_0 with J the signed shift by N/2 (orthogonal, skew), so |w_0 +- w_1|^2 = 2 V; union over 256 bits, 2 combinations, 2 signs.
    T = B1 - 2 - Dv if rep == 1 else need2 - 2 * (2 + Dv); pref = 512 if rep == 1 else 1024; out["T"] = T; dist = lawV(); V = np.arange(len(dist))
    for name, eta in ETA.items():
        sigma = eta * 1.17 * sqrt(Q); s2 = sigma * sigma * rep
        lg = lambda lam: (log(pref) - lam * T + 2 * N * log(sum(p * exp(s2 * lam * lam / 2 * e * e) for e, p in CBD2.items()))) / log(2)
        lam, v = golden(lg, 1e-8, 5e-4)
        with np.errstate(divide="ignore", over="ignore"):
            g = np.where(V > 0, np.minimum(1.0, pref * np.exp(-T * T / (2.0 * s2 * np.maximum(V, 1)))), 0.0)
        out[name] = {"sigma": sigma, "1/lambda": 1 / lam, "log2 p_forward (Chernoff, MGF over chi)": v,
                     "log2 p_forward (conditional on (r,e1), exact law of V)": log(float((dist * g).sum()) * (1 + 1e-9) + 1e-180) / log(2)}
    return out

def skew_check():
    """|(+-I +- J) v|^2 = 2 |v|^2 for J = multiplication by x^(N/2) in Z[x]/(x^N + 1), on random integer vectors (exact)"""
    rng = np.random.default_rng(1); h = N // 2
    for _ in range(200):
        v = rng.integers(-1000, 1001, N).astype(object); Jv = np.concatenate([-v[h:], v[:h]])
        assert int((v * Jv).sum()) == 0
        for a in (1, -1):
            for b in (1, -1): assert int(((a * v + b * Jv) ** 2).sum()) == 2 * int((v * v).sum())
    return "ok, 200 vectors"

if __name__ == "__main__":
    res = {"eta": ETA, "signed-shift identity": skew_check()}
    for Q in (16760833, 8380417):
        assert all(Q % p for p in range(2, int(sqrt(Q)) + 1)) and (Q - 1) % (2 * N) == 0
    res["rows"] = [row(16760833, 24, 3, 1, "1"), row(16760833, 24, 4, 1, "2"), row(8380417, 23, 3, 2, "3")]
    json.dump(res, open("fail_2048.json", "w"), indent=1); print(json.dumps(res, indent=1))
