#!/usr/bin/env python3
"""P4: overflow bound for the fixed-size Rice (k = 12) payload of one stored identity key at N = 2048 (PILOT4_N2048.md).
Exploratory; nothing is adopted.  Independent check of a bound proposed by Astra (its derivation was not available).

Encoding (extract_bench.rice_encode, k = 12): per coefficient x of s2: 1 sign bit, 12 low bits of |x|, floor(|x| / 4096)
zeros, one stop bit; zero-padded to a byte.  bits(s2) = 14 N + sum_i floor(|x_i| / 4096).  A P-byte payload overflows
iff bits(s2) > 8 P, i.e. iff S := sum_i phi(x_i) > B := 8 P - 14 N, phi(x) = floor(|x| / 4096).

Forward law (IBE_BURN.md 3.11(c), E1 of 3.2): s <- D_{Z^2N, sigma}, c = s1 + s2 h; so the N coefficients of s2 are
INDEPENDENT D_{Z, sigma}, sigma = eta * 1.17 * sqrt(q).  This is the law of the stored key when the identity point c is
uniform (random-oracle Hid) -- it is not a statement about a fixed c.
  Chernoff:  P_fwd(S > B) = P(S >= B + 1) <= min_lam exp(-lam (B + 1)) M(lam)^N,   M(lam) = E exp(lam phi(x)).
  M(lam) is enclosed with mpmath intervals: bucket sums rho([j M, (j+1) M)) for j < J directly, the remainder by a
  geometric bound; the normaliser rho(Z) from below by the same direct sum (a lower bound on the denominator).
One identity -> real sampler (3.2/3.7/3.11 premises, C0-C3 for the key): P_real <= (P_fwd * R)^((a-1)/a), a = 513,
ln R <= 1.9514154462340227e-08 (p3_budget.json, per extraction).  Union over the 131,072 slots: * 2^17.
Cross-check (NOT rigorous, no interval arithmetic): the exact law of S by fixed-point polynomial powering (truncated
at degree DMAX; fixed-point floor rounding), to see how much the Chernoff step loses.
usage: python3 rice_2048.py"""
import json, os, sys
from mpmath import iv, mp
iv.prec = 220; mp.prec = 220; I = iv.mpf
N, K, M = 2048, 12, 4096; ETA = "1.298280334344292"; A = 513; LNR = "1.9514154462340227e-08"; SLOTS = 131072
here = os.path.dirname(os.path.abspath(__file__))
def buckets(Q, J):
    """interval enclosures of w_j = sum_{jM <= |k| < (j+1)M} rho(k), j < J; rem[lam] bounding function; lower bound of rho(Z)"""
    sig = I(ETA) * I("1.17") * iv.sqrt(Q); c = 1 / (2 * sig * sig); w = []
    for j in range(J):
        s = I(0)
        for k in range(j * M, (j + 1) * M): s += iv.exp(-c * k * k) * (1 if k == 0 else 2)
        w.append(s)
    return sig, c, w
def mgf_upper(c, w, lam, Zlow):
    """upper bound of E exp(lam phi): sum_j w_j e^(lam j) + tail, over the lower bound Zlow of rho(Z).
    Tail k >= K0 = J M: phi(k) <= k / M, terms t_k = 2 exp(-c k^2 + lam k / M), t_(k+1) / t_k = exp(-c (2k+1) + lam / M) <= r < 1."""
    J = len(w); K0 = J * M; r = iv.exp(-c * (2 * K0 + 1) + I(lam) / M); assert r.b < 1
    tail = 2 * iv.exp(-c * K0 * K0 + I(lam) * K0 / M) / (1 - r)
    return (sum(w[j] * iv.exp(I(lam) * j) for j in range(J)) + tail) / Zlow
def log2hi(x): return float(mp.mpf((iv.log(x) / iv.log(2)).b))
def exact_tail(pj, Bs, DMAX=6000, FB=1400):
    """non-rigorous cross-check: coefficients of (sum_j p_j z^j)^N by Kronecker powering in fixed point (FB fractional bits)"""
    W = 2 * FB + 40; one = 1 << FB; mask = (1 << W) - 1
    def pack(v): return sum(x << (W * i) for i, x in enumerate(v))
    def unpack(n, L): return [(n >> (W * i)) & mask for i in range(L)]
    def mul(a, b):
        L = min(len(a) + len(b) - 1, DMAX + 1); p = unpack(pack(a) * pack(b), L); return [x >> FB for x in p]
    base = [int(mp.floor(p * one)) for p in pj]; acc = [one]; e = N
    while e:
        if e & 1: acc = mul(acc, base)
        e >>= 1
        if e: base = mul(base, base)
    out = {}
    for B in Bs:
        t = sum(acc[B + 1:]); out[B] = float(mp.log(mp.mpf(t) / one, 2)) if t else None
    return out, float(mp.log(mp.mpf(sum(acc)) / one, 2))
res = {"N": N, "rice k": K, "eta": float(ETA), "order a": A, "ln R per extraction": float(LNR), "slots": SLOTS, "precision bits": iv.prec, "rows": []}
J = 14
for Q in (16760833, 8380417):
    sig, c, w = buckets(Q, J); K0 = J * M
    rz = iv.exp(-c * (2 * K0 + 1)); Zrest = 2 * iv.exp(-c * K0 * K0) / (1 - rz); Zlow = I(mp.mpf(sum(w).a)); Zhi = sum(w) + Zrest
    mean_hi = (sum(j * w[j] for j in range(J)) + 2 * iv.exp(-c * K0 * K0) * (I(K0) / M + 1) / (1 - rz) ** 2) / Zlow
    row = {"q": Q, "sigma": float(mp.mpf(sig.a)), "mean of phi (upper)": float(mp.mpf(mean_hi.b)), "mean payload bytes (upper)": float(mp.mpf(((14 * N + N * mean_hi) / 8).b)),
           "P(phi = j), j < 8 (midpoints)": [float(mp.mpf((w[j] / Zhi).mid)) for j in range(8)], "payloads": []}
    pj = [mp.mpf((w[j] / Zhi).mid) for j in range(J)]; Ps = (3840, 3856, 3872, 3904, 3936, 3968, 4000, 4032, 4064); Bs = [8 * P - 14 * N for P in Ps]
    ex, tot = exact_tail(pj, Bs)
    for P, B in zip(Ps, Bs):
        best = None
        for t in range(1, 400):                                       # grid of lam; any lam > 0 gives a valid bound
            lam = mp.mpf(t) / 100; b = -I(lam) * (B + 1) + N * iv.log(mgf_upper(c, w, lam, Zlow))
            if best is None or b.b < best[0].b: best = (b, float(lam))
            elif b.b > best[0].b + 5: break
        lnf = best[0]; lnreal = (lnf + I(LNR)) * (A - 1) / A; ln_all = lnreal + iv.log(SLOTS)
        l2 = lambda x: float(mp.mpf((x / iv.log(2)).b))
        row["payloads"].append({"payload bytes": P, "B = 8P - 14N": B, "lam": best[1], "pool MiB": P * SLOTS / 2 ** 20,
                                "forward law, one identity, log2 (Chernoff, upper)": l2(lnf), "after transfer, one identity, log2 (upper)": l2(lnreal),
                                "after transfer, union over 131072 slots, log2 (upper)": l2(ln_all),
                                "cross-check, exact law of S, forward, one identity, log2 (not rigorous)": ex[B]})
    row["cross-check total mass log2 (should be ~0)"] = tot; res["rows"].append(row)
json.dump(res, open(os.path.join(here, "rice_2048.json"), "w"), indent=1); print(json.dumps(res, indent=1))
