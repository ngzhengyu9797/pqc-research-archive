#!/usr/bin/env python3
"""Honest decoding-failure bounds for IB-BP under the forward law (IBE_BURN.md section 4b), then transferred to the
E-1/C-1 law by the Renyi bound of 3.11.  Everything is an upper bound; float64 is used for the final numbers
(the quantities are sums of positive terms; no cancellation), with the exhaustive residue checks in exact integers.

Rows:  A  chi = centred binomial eta 2 (variance 1), rep 1, du 23, dv 4   (3,488 B)
       B  chi = uniform {-1,0,1},                    rep 1, du 22, dv 4   (3,360 B)
       C  chi = centred binomial eta 4 (variance 2), rep 4, du 21, dv 3   (4,256 B)
"""
import json, itertools, sys
from math import sqrt, log, log2, exp, comb
import numpy as np
Q = 8380417; N = 1024; M = (Q + 1) // 2
SIGMIN = 1.298280334344292; SIGMA = SIGMIN * 1.17 * sqrt(Q)             # extract_bench.py, SIGMA_MODE=falcon
LNR_CALL = 4.757092411243042e-12; LNR_THETA = 1.455198e-11; A_ORDER = 513
LNR_ONE = 2048 * LNR_CALL + LNR_THETA                                    # one identity, 3.11(e) step 3

def comp(x, d): return ((x.astype(np.int64) << d) + Q // 2) // Q % (1 << d)
def decomp(y, d): return (y.astype(np.int64) * Q + (1 << (d - 1))) >> d
def cdelta(d):
    """delta(y) = decomp(comp(y)) - y as a centred residue, for every y in Z_q"""
    y = np.arange(Q, dtype=np.int64); z = (decomp(comp(y, d), d) - y) % Q
    return np.where(z > Q // 2, z - Q, z)

def chi(name):
    if name == "tern": return {-1: 1/3, 0: 1/3, 1: 1/3}
    eta = {"cbd2": 2, "cbd4": 4}[name]
    return {k - eta: comb(2 * eta, k) / 4 ** eta for k in range(2 * eta + 1)}

def decoder_check_rep1():
    """exhaustive: for which noise n does the benchmark decoder return m?  returns the largest B with |n| <= B always correct"""
    n = np.arange(-(Q // 2), Q // 2 + 1, dtype=np.int64); ok = np.ones(len(n), bool)
    for m in (0, 1):
        w = (n + m * M) % Q; dec = ((w + Q // 4) % Q) // M; ok &= (dec == m)
    bad = np.abs(n[~ok]); return int(bad.min()) - 1

def transfer(log2p, k):
    """P_real(E) <= (P_forward(E) * R_a)^((a-1)/a), R_a over k independent identities"""
    return (A_ORDER - 1) / A_ORDER * (log2p + k * LNR_ONE / log(2))

res = {"q": Q, "N": N, "sigma": SIGMA, "lnR_513_one_identity": LNR_ONE}
B1 = decoder_check_rep1(); res["rep1 decoder correct for |noise| <="] = B1

def mgf_coord_plain(c, a):
    return sum(p * exp(a * e * e) for e, p in c.items())

def mgf_coord_comp(c, dl, a):
    """max over t in Z_q of E_e exp(a (e + delta(t + e))^2): the e1 coordinate after u compression, t = (r h)_j arbitrary"""
    t = np.arange(Q, dtype=np.int64); acc = np.zeros(Q)
    for e, p in c.items(): acc += p * np.exp(a * (e + dl[(t + e) % Q]).astype(np.float64) ** 2)
    return float(acc.max())

def best(fun, lo, hi, it=80):
    """golden-section minimum of a unimodal function of lambda (any lambda gives a valid bound)"""
    g = (sqrt(5) - 1) / 2; a, b = lo, hi; c = b - g * (b - a); d = a + g * (b - a); fc, fd = fun(c), fun(d)
    for _ in range(it):
        if fc < fd: b, d, fd = d, c, fc; c = b - g * (b - a); fc = fun(c)
        else: a, c, fc = c, d, fd; d = a + g * (b - a); fd = fun(d)
    return (c, fc) if fc < fd else (d, fd)

def row_rep1(name, c, du, dv, tag):
    dlv = cdelta(dv); Dv = int(np.abs(dlv).max()); emax = max(c)
    if du >= 23:
        y = np.arange(Q, dtype=np.int64); assert (decomp(comp(y, du), du) == y).all(); dlu = None; Du = 0
    else: dlu = cdelta(du); Du = int(np.abs(dlu).max())
    T = B1 - emax - Dv                    # failure of a bit implies |X| > T, X the coefficient of r s1 - (e1 + delta_u) s2
    out = {"row": tag, "chi": name, "du": du, "dv": dv, "max |delta_v|": Dv, "max |delta_u|": Du, "T (failure implies |X| > T)": T}
    def lg(lam, k):
        """log2 of the bound on P(k given distinct slots all fail), forward law: (512)^k e^{-k lam T} E exp(k a V)"""
        a = k * (SIGMA * lam) ** 2 / 2
        mr = mgf_coord_plain(c, a); me = mgf_coord_plain(c, a) if dlu is None else mgf_coord_comp(c, dlu, a)
        return (k * log(512) - k * lam * T + N * (log(mr) + log(me))) / log(2)
    if tag == "A":
        out["Ng: lambda = 1/22000, log2 p_forward"] = lg(1 / 22000, 1); out["Ng: after transfer"] = transfer(lg(1 / 22000, 1), 1)
    for k in (1, 2, 3, 4):
        lam, v = best(lambda l: lg(l, k), 1e-6, 2e-4 / k) if dlu is None else best(lambda l: lg(l, k), 1e-6, 2e-4 / k, it=25)
        out["k=%d" % k] = {"lambda": lam, "1/lambda": 1 / lam, "log2 p_forward": v, "log2 p_E1C1": transfer(v, k)}
    if dlu is not None:
        t = np.arange(Q, dtype=np.int64)
        def lgh(lam):
            a = (SIGMA * lam) ** 2 / 2; acc = np.zeros(Q)
            for e, p in c.items(): acc += p * np.exp(a * (e + dlu[(t + e) % Q]).astype(np.float64) ** 2)
            return (log(512) - lam * T + N * (log(mgf_coord_plain(c, a)) + log(float(acc.mean())))) / log(2)
        lam, v = best(lgh, 1e-6, 2e-4, it=25); out["HEURISTIC (rh uniform, coordinates independent) k=1"] = {"lambda": lam, "log2 p_forward": v}
        pat = np.stack([e + dlu[(t + e) % Q] for e in sorted(c)], 1); pats, cnt = np.unique(pat, axis=0, return_counts=True)
        out["patterns of e + delta_u(t + e) and their share of Z_q"] = [[p.tolist(), float(n / Q)] for p, n in zip(pats, cnt)]
    return out

def row_rep1_exactV(name, c, T):
    """sharper, no compression of u: given (r, e1), X is a centred sub-Gaussian with parameter sigma^2 V, V = |r|^2 + |e1|^2;
    exact law of V by convolution; P(k slots fail) <= E min(1, 512 exp(-T^2 / (2 sigma^2 V)))^k"""
    sq = {}
    for e, p in c.items(): sq[e * e] = sq.get(e * e, 0) + p
    base = np.zeros(max(sq) + 1); 
    for s, p in sq.items(): base[s] = p
    dist = np.array([1.0]); pw = base.copy(); n = 2 * N
    while n:
        if n & 1: dist = np.convolve(dist, pw)
        pw = np.convolve(pw, pw); n >>= 1
    V = np.arange(len(dist)); out = {"sum of law of V": float(dist.sum()), "E V": float((dist * V).sum())}
    with np.errstate(divide="ignore"):
        g = np.where(V > 0, np.minimum(1.0, 512 * np.exp(-T * T / (2 * SIGMA ** 2 * np.maximum(V, 1)))), 0.0)
    for k in (1, 2, 3, 4):
        v = log2(float((dist * g ** k).sum()) * (1 + 1e-9)); out["k=%d" % k] = {"log2 p_forward": v, "log2 p_E1C1": transfer(v, k)}
    return out

def row_rep4(name, c, du, dv, tag):
    """bit b is carried by coefficients b + 256 t, t = 0..3; decoder: y_t = circular |w_t|, bit = 1 iff sum y_t >= THR."""
    dlv = cdelta(dv); Dv = int(np.abs(dlv).max()); dlu = cdelta(du); Du = int(np.abs(dlu).max()); emax = max(c)
    THR = Q - 1                                  # midpoint of 0 and 4 * (q-1)/2
    # m = 0: wrong iff sum y >= THR, y_t <= |n_t|            -> sum |n_t| >= THR
    # m = 1: wrong iff sum y <  THR, y_t >= (q-1)/2 - |n_t|  -> sum |n_t| > 4 (q-1)/2 - THR
    need = min(THR, 4 * ((Q - 1) // 2) - THR + 1)             # failure implies sum_t |n_t| >= need
    T = need - 4 * (emax + Dv)                                # failure implies sum_t |X_t| >= T
    out = {"row": tag, "chi": name, "du": du, "dv": dv, "max |delta_v|": Dv, "max |delta_u|": Du, "decoder threshold": THR,
           "T (failure implies sum of 4 |X| >= T)": T}
    vals = sorted(c); pr = np.array([c[e] for e in vals])
    # laws of x = e + delta_u(t + e) over e <- chi, for every t in Z_q: a "pattern"; x lies in [-L, L]
    t = np.arange(Q, dtype=np.int64); pat = np.stack([e + dlu[(t + e) % Q] for e in vals], 1)
    pats, cnt = np.unique(pat, axis=0, return_counts=True); L = int(np.abs(pats).max()); out["distinct patterns of e + delta_u(t + e)"] = int(len(pats))
    out["range of e + delta_u"] = L
    def law(p):
        v = np.zeros(2 * L + 1)
        for x, w in zip(p, pr): v[x + L] += w
        return v
    PI = np.stack([law(p) for p in pats]); PIavg = (PI * cnt[:, None]).sum(0) / Q; PIr = law(np.array(vals))
    eps = [(1,) + s for s in itertools.product((1, -1), repeat=3)]       # up to a global sign
    g = np.meshgrid(*[np.arange(-L, L + 1)] * 4, indexing="ij")
    def quad(e):
        """||E rho||^2 on the grid [-L, L]^4, E = sum e_t y^t in Z[y]/(y^4+1)"""
        tot = 0
        for i in range(4):
            s = 0
            for j in range(4):
                k = (i - j) % 4; sg = e[j] * (-1 if i - j < 0 else 1); s = s + sg * g[k]
            tot = tot + s * s
        return tot.astype(np.float64)
    qd = {e: quad(e) for e in eps}
    def lg(lam, k, heur=False):
        a = k * (SIGMA * lam) ** 2 / 2; worst = -1e300
        for e in eps:
            K = np.exp(a * qd[e])
            mr = float(np.einsum("abcd,a,b,c,d->", K, PIr, PIr, PIr, PIr))
            if heur: me = float(np.einsum("abcd,a,b,c,d->", K, PIavg, PIavg, PIavg, PIavg))
            else: me = float(np.einsum("abcd,pa,qb,rc,sd->pqrs", K, PI, PI, PI, PI, optimize=True).max())
            worst = max(worst, log(mr) + log(me))
        return (k * log(256 * 16) - k * lam * T + (N // 4) * worst) / log(2)
    for k in (1, 2, 3, 4):
        lam, v = best(lambda l: lg(l, k), 1e-7, 6e-5 / k, it=30)
        out["k=%d" % k] = {"lambda": lam, "1/lambda": 1 / lam, "log2 p_forward": v, "log2 p_E1C1": transfer(v, k)}
    lam, v = best(lambda l: lg(l, 1, True), 1e-7, 6e-5, it=30)
    out["HEURISTIC (rh uniform, coordinates independent) k=1"] = {"lambda": lam, "log2 p_forward": v}
    return out

if __name__ == "__main__":
    A = row_rep1("cbd2", chi("cbd2"), 23, 4, "A"); A["exact law of V"] = row_rep1_exactV("cbd2", chi("cbd2"), A["T (failure implies |X| > T)"])
    res["A"] = A; print(json.dumps(A, indent=1), flush=True)
    Bq = row_rep1("tern", chi("tern"), 22, 4, "B"); res["B"] = Bq; print(json.dumps(Bq, indent=1), flush=True)
    C = row_rep4("cbd4", chi("cbd4"), 21, 3, "C"); res["C"] = C; print(json.dumps(C, indent=1), flush=True)
    json.dump(res, open("fail_bound.json", "w"), indent=1)
