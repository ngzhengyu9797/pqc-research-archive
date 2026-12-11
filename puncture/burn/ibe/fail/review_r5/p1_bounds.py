#!/usr/bin/env python3
"""Part 1 (independent derivation) numerics for IB-BP honest decoding failure.
Written before reading sections 4b(e), 4c, the reviews, or anything under fail/.
Bounds are for the forward law, valid for EVERY h (worst case over a = r h coefficientwise)."""
import numpy as np, json, sys, itertools, time
from math import comb, log, log2, exp, sqrt, pi, erfc, lgamma
import mpmath as mp

Q = 8380417; N = 1024
SIGMA = 1.298280334344292 * 1.17 * sqrt(Q)
LNR1 = 2048 * 4.757092411243042e-12 + 1.455198e-11   # premise, per slot
ALPHA = 512 / 513

def comp(x, d): return ((x.astype(np.int64) << d) + Q // 2) // Q % (1 << d)
def dec_near(y, d): return (y.astype(np.int64) * Q + (1 << (d - 1))) >> d
def dec_low(y, d):  return (-((-(2 * y.astype(np.int64) - 1) * Q) >> (d + 1))) % Q   # ceil((2y-1)q/2^(d+1)) mod q
def centred(x): x = x % Q; return np.where(x > Q // 2, x - Q, x)

def chi_pmf(name):
    if name == "ternary": return {-1: 1/3, 0: 1/3, 1: 1/3}
    eta = int(name[3:]); return {k - eta: comb(2 * eta, k) / 4 ** eta for k in range(2 * eta + 1)}

_delta_cache = {}
def delta_table(d, mode):
    """delta(x) = centred(Decompress(Compress(x))) - x) for all x in Z_q (exhaustive)."""
    if (d, mode) not in _delta_cache:
        x = np.arange(Q, dtype=np.int64)
        y = comp(x, d)
        xr = dec_near(y, d) if mode == "nearest" else dec_low(y, d)
        _delta_cache[(d, mode)] = centred(xr - x).astype(np.int16) if d > 8 else centred(xr - x)
    return _delta_cache[(d, mode)]

def eps_classes(chi, du, mode):
    """For every a in Z_q: the map e -> eps = e + delta_u(a+e).  Returns the list of distinct maps."""
    sup = sorted(chi); dl = delta_table(du, mode).astype(np.int64)
    a = np.arange(Q, dtype=np.int64)
    cols = [e + dl[(a + e) % Q] for e in sup]
    B = max(int(np.abs(c).max()) for c in cols)
    key = np.zeros(Q, dtype=np.int64)
    for c in cols: key = key * (2 * B + 1) + (c + B)
    _, idx = np.unique(key, return_index=True)
    return [tuple(int(c[i]) for c in cols) for i in idx], B

def sup_survival_to_pmf(pmfs, size):
    """Pointwise max of survival functions of pmfs on {0..size-1} -> dominating pmf."""
    S = np.zeros(size + 1)
    for p in pmfs:
        s = np.concatenate([np.cumsum(p[::-1])[::-1], [0.0]])
        S = np.maximum(S, s)
    S[0] = 1.0
    return S[:-1] - S[1:]

def conv_pow(p, n):
    """n-fold direct convolution (no FFT: all terms positive, relative accuracy kept in the tails)."""
    res = np.array([1.0]); base = np.asarray(p, dtype=np.float64)
    while n:
        if n & 1: res = np.convolve(res, base)
        n >>= 1
        if n: base = np.convolve(base, base)
    return res

def delta_lattice(L):
    """sum over nonzero points of the projected lattice: sum_k (2k+3)^(2N-1) exp(-2 pi^2 sigma^2 k^2 / L)."""
    mp.mp.dps = 30
    return float(sum(mp.exp((2 * N - 1) * mp.log(2 * k + 3) - 2 * mp.pi ** 2 * SIGMA ** 2 * k * k / L) for k in range(1, 6)))

def Qf(x): return 0.5 * erfc(x / sqrt(2.0))

def tails(T, shift, norm2, L0, dl):
    """Upper bounds on P(<b,g> >= T | b), g ~ D_{Z,sigma}^{2N}, ||b||^2 = norm2, ||b||_inf <= shift.
    Returns (chernoff, sharp)."""
    s = SIGMA * np.sqrt(np.maximum(norm2, 1e-300))
    ch = np.exp(-(T / s) ** 2 / 2)
    from scipy.special import erfc as serfc
    sh = (1 + dl) * 0.5 * serfc((T - shift) / s / sqrt(2.0))
    sh = np.where(norm2 <= L0, np.minimum(sh, ch), ch)
    z = norm2 == 0
    return np.where(z, 0.0, ch), np.where(z, 0.0, sh)

ROWS = [("A", "cbd2", 1, 23, 4, "nearest"), ("B", "ternary", 1, 22, 4, "nearest"), ("B-low", "ternary", 1, 22, 4, "low"),
        ("D-nearest", "cbd2", 1, 22, 4, "nearest"), ("D", "cbd2", 1, 22, 4, "low"), ("E", "cbd2", 1, 23, 3, "nearest"),
        ("F", "ternary", 1, 22, 3, "low"), ("C", "cbd4", 4, 21, 3, "nearest")]
L0 = 100000.0
DL = delta_lattice(L0)
UNDERFLOW_SLACK = 1e-280

def l2(x): return float("-inf") if x <= 0 else log2(x)

def row_bounds(name, chiname, rep, du, dv, mode, K=4):
    chi = chi_pmf(chiname); Bchi = max(chi); sup = sorted(chi); pe = np.array([chi[e] for e in sup])
    dvmax = int(np.abs(delta_table(dv, "nearest")).max())
    classes, Beps = eps_classes(chi, du, mode)
    out = dict(row=name, chi=chiname, rep=rep, du=du, dv=dv, mode=mode, delta_v_max=dvmax,
               delta_u_range=[int(delta_table(du, mode).min()), int(delta_table(du, mode).max())],
               eps_classes=len(classes), eps_absmax=Beps)
    if rep == 1:
        T = Q // 4 - Bchi - dvmax; shift = max(Bchi, Beps)
        pr2 = np.zeros(Bchi ** 2 + 1)
        for e, p in chi.items(): pr2[e * e] += p
        pm = []
        for c in classes:
            p = np.zeros(Beps ** 2 + 1)
            for eps, w in zip(c, pe): p[eps * eps] += w
            pm.append(p)
        zstar = sup_survival_to_pmf(pm, Beps ** 2 + 1)
        Wp = np.convolve(conv_pow(pr2, N), conv_pow(zstar, N)); Wv = np.arange(len(Wp), dtype=np.float64)
        ch, sh = tails(T, shift, Wv, L0, DL)
        res = {}
        for lab, t in (("chernoff", ch), ("sharp", sh)):
            f = np.minimum(1.0, 256 * 2 * t)
            res[lab] = {"p1": float((Wp * f).sum()) + UNDERFLOW_SLACK, "pK": float((Wp * f ** K).sum()) + UNDERFLOW_SLACK}
        out.update(T=T, shift=shift, EW=float((Wp * Wv).sum()), z_ratio_at_EW=T / (SIGMA * sqrt((Wp * Wv).sum())))
    else:
        T = Q - 1 - 4 * (Bchi + dvmax); shift = 4 * max(Bchi, Beps)
        def cyc(v, sgn):  # v: 4 arrays; W_cyc + sgn * A_cyc
            a, b, c, d = v
            return a*a + b*b + c*c + d*d + sgn * (a*b + b*c + c*d - d*a)
        grid = np.array(list(itertools.product(range(len(sup)), repeat=4)))
        wgt = pe[grid].prod(1)
        res_sign = {}
        for sgn in (+1, -1):
            sv = np.array(sup)
            qr = cyc([sv[grid[:, i]] for i in range(4)], sgn)
            size_r = int(qr.max()) + 1; pr = np.bincount(qr, weights=wgt, minlength=size_r)
            carr = np.array(classes)                       # K x |sup|
            size_e = 2 * 4 * Beps ** 2 + 1; S = np.zeros(size_e + 1)
            for tup in itertools.product(range(len(classes)), repeat=4):
                qe = cyc([carr[tup[i]][grid[:, i]] for i in range(4)], sgn)
                p = np.bincount(qe, weights=wgt, minlength=size_e)
                S = np.maximum(S, np.concatenate([np.cumsum(p[::-1])[::-1], [0.0]]))
            S[0] = 1.0; zstar = S[:-1] - S[1:]
            Qp = np.convolve(conv_pow(pr, N // 4), conv_pow(zstar, N // 4))
            res_sign[sgn] = Qp
        res = {}
        for lab in ("chernoff", "sharp"):
            p1 = 0.0; pK = 0.0
            for sgn in (+1, -1):
                Qp = res_sign[sgn]; Qv = np.arange(len(Qp), dtype=np.float64)
                ch, sh = tails(T, shift, 4 * Qv, L0, DL); t = ch if lab == "chernoff" else sh
                p1 += float((Qp * np.minimum(1.0, 256 * 8 * t)).sum())
                pK += float((Qp * np.minimum(1.0, 256 * 16 * t) ** K).sum())
            res[lab] = {"p1": p1 + UNDERFLOW_SLACK, "pK": pK + UNDERFLOW_SLACK}
        Qp = res_sign[1]; EQ = float((Qp * np.arange(len(Qp))).sum())
        out.update(T=T, shift=shift, E_Qplus=EQ, z_ratio_at_EQ=T / (SIGMA * sqrt(4 * EQ)))
    for lab in res:
        for k, kk in (("p1", 1), ("pK", K)):
            fwd = res[lab][k]
            res[lab]["log2_" + k + "_forward"] = l2(fwd)
            res[lab]["log2_" + k + "_real"] = ALPHA * (l2(fwd) + kk * LNR1 / log(2))
    out["bounds"] = res
    return out

if __name__ == "__main__":
    print("sigma", SIGMA, "lnR1", LNR1, "delta_lattice(L0)", DL)
    allr = []
    for r in ROWS:
        t = time.time(); o = row_bounds(*r); allr.append(o)
        b = o["bounds"]
        print(f"{o['row']:10s} T={o['T']} dv_max={o['delta_v_max']} du_range={o['delta_u_range']} classes={o['eps_classes']} |eps|<={o['eps_absmax']}"
              f" | chernoff p1 2^{b['chernoff']['log2_p1_forward']:.2f} p4 2^{b['chernoff']['log2_pK_forward']:.2f}"
              f" | sharp p1 2^{b['sharp']['log2_p1_forward']:.2f} p4 2^{b['sharp']['log2_pK_forward']:.2f}"
              f" | real sharp p1 2^{b['sharp']['log2_p1_real']:.2f} p4 2^{b['sharp']['log2_pK_real']:.2f}  [{time.time()-t:.0f}s]", flush=True)
    json.dump(allr, open(sys.argv[1] if len(sys.argv) > 1 else "p1_bounds.json", "w"), indent=1)
