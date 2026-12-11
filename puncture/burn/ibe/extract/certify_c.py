#!/usr/bin/env python3
"""Upper bound on  ln R_a(P_C || S_exact)  per call of SamplerZ revision C (samplerz_c.py), a = 513, uniform
over a box of inputs and perturbations.  Derivation: IBE_BURN.md 3.6.  Summary of what is enclosed:

  sampler inputs (binary64):  mu' any with |mu'| < 2^52,  sigma' in [SIGMIN, STOP]
  ideal law S_exact = D_{Z, mu, sigma} with  mu = mu' - c, |c| <= dc   and   sigma = sigma'/(1+t), |t| <= ds.
  With s = floor(mu'), r' = mu' - s (exact in binary64), k = z - s in [-18, 19], m = k - r':
     P_C(k)  prop.to  tau_k * alpha_k * exp(-m^2/(2 sigma'^2)),
     tau_k   = (RCDT probability of z0(k)) * exp(z0^2 * INV_2SIGMA2)   (exact rational * exp; enclosed with mpmath.iv)
     alpha_k = (acceptance probability zc/2^64 of revision C) / (ccs_eff * exp(-x')),  x' the exact real value of
               the rejection exponent at the binary64 inputs.  alpha_k in [alpha_lo, 1 + E_ALPHA], see 3.6.
  1 + eps_k = P_C(k)/S(k) = q_k (1 + out) / (1 + sum_j w_j (q_j - 1)),  q_k = tau_k alpha_k exp(d_k),
     d_k = ((m+c)^2 (1+t)^2 - m^2) / (2 sigma'^2),  w_j = S restricted to the 38 support points, out = S-mass ratio outside.
  R^(a-1) = 1 + sum_{k in Z} S(k) phi(eps_k),  phi(e) = (1+e)^a - 1 - a e  (convex, phi(0)=0, eps = -1 off support),
so  ln R <= [ sum_k S_hi(k) max(phi(eps_lo), phi(eps_hi)) + (a-1) out_hi ] / (a-1).

The box (r', sigma') x (c, t) is cut into cells; every quantity is enclosed by interval arithmetic over each cell.
The interval arithmetic is done in binary64 with numpy and each enclosure is padded outward by PAD (relative) --
this is a computer-assisted bound with explicit padding, NOT a formally verified interval computation; the constants
(tau, polynomial error) come from mpmath.iv.  check_cells() compares against the exact law of the code at random
points of the box as a soundness test.
usage: FALCON_PY=... python3 certify_c.py"""
import sys, os, json, random
from fractions import Fraction as F
import numpy as np, mpmath as mp
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import samplerz as sz
from mpmath import iv
iv.prec = 200; mp.mp.prec = 300
LO = lambda x: mp.make_mpf(x._mpi_[0]); HI = lambda x: mp.make_mpf(x._mpi_[1])
A_ORD = 513
SIGMIN = 1.298280334344292
SIG_TOP_EXACT = 1.7772159496839013       # sigma_min * 1.17^2, exact-arithmetic leaf lemma upper limit
TARGET = 2.0**-8 / (131068 * 2048)
PAD = 1e-12
U = 2.0**-53

# ---------- constants ----------
R = sz.RCDT
PH = [2**72 - R[0]] + [R[k-1] - (R[k] if k < len(R) else 0) for k in range(1, len(R) + 1)]
assert sum(PH) == 2**72 and all(p > 0 for p in PH)
C0 = F(sz.INV_2SIGMA2)                    # the binary64 constant as an exact rational
def tau_bounds():
    c0 = iv.mpf(C0.numerator) / iv.mpf(C0.denominator)
    t = [iv.mpf(PH[k]) * iv.exp(k * k * c0) / iv.mpf(PH[0]) - 1 for k in range(19)]   # tau_k - 1, normalised by tau_0
    return np.array([float(LO(x)) for x in t]) * (1 + 1e-15), np.array([float(HI(x)) for x in t]) * (1 - 1e-15)
def poly_error():
    """sup over r in [-2^-30, ln2 + 2^-30] of |p(r) - exp(-r)|, p the exact real polynomial behind approxexp"""
    Cs = sz.C; lo = -mp.mpf(2)**-30; hi = mp.log(2) + mp.mpf(2)**-30
    d = [iv.mpf(Cs[12 - i]) / 2**63 * (-1)**i - (-1)**i / iv.mpf(mp.factorial(i)) for i in range(13)]
    n = 4096; worst = mp.mpf(0)
    for j in range(n):
        x = iv.mpf([float(lo + (hi - lo) * j / n) - 1e-15, float(lo + (hi - lo) * (j + 1) / n) + 1e-15])
        acc = iv.mpf(0)
        for i in range(12, -1, -1): acc = acc * x + d[i]
        worst = max(worst, abs(LO(acc)), abs(HI(acc)))
    tail = hi**13 / mp.factorial(13) * mp.exp(mp.mpf(2)**-30)     # Lagrange remainder of the degree-12 Taylor polynomial
    return worst + tail
E_POLY_ABS = float(poly_error()) * (1 + 1e-9)
# relative to exp(-r) >= exp(-(ln2 + 2^-30)); integer truncations in approxexp: <= 6.6 units of 2^-63 in the Horner loop
# (|E_{i+1}| <= r|E_i| + 2), one unit of 2^-64 in the final product, relative to ccs_eff*exp(-r) >= 0.36.
E_POLY = E_POLY_ABS * 2.0000001 + 16 * 2.0**-63
E_X = 2.0**-42          # |x_fp - x'|: (z-r)^2*dss carries <= 5u relative (x1 <= 107.1), z0^2*INV_2SIGMA2 <= u relative (<= 48.9), final subtraction <= u*107.1
E_R = 64 * abs(sz.LN2 - float(mp.log(2))) * 1.01 + 150 * U   # |r_fp - (x_fp - s ln 2)|: LN2 is a 12-digit constant
E_ALPHA = float(np.expm1(E_X + E_R)) + E_POLY * 1.0000001
X_CUT = 63 * float(mp.log(2)) - 1e-6      # x' below this => raw_shift <= 63 for certain; above => alpha_lo := 0

def imul(al, ah, bl, bh):
    p = np.stack(np.broadcast_arrays(al * bl, al * bh, ah * bl, ah * bh)); return p.min(0), p.max(0)

def phi_up(e):
    """upper bound on phi(e) = (1+e)^a - 1 - a e"""
    e = np.maximum(e, -1.0); a = A_ORD
    small = a * (a - 1) / 2 * e * e * np.where(e > 0, np.exp((a - 2) * np.log1p(np.maximum(e, 0))), 1.0)   # Taylor, Lagrange remainder
    return small * (1 + PAD)

def bound(dc, ds, stop, nr=64, nsig=64, nsub=16, sub=None):
    """sup over the box of the upper bound on ln R_a.  Returns (bound, argmax info)"""
    tl, th = tau_bounds()
    ks = np.arange(-18, 20); z0 = np.where(ks >= 1, ks - 1, -ks)
    tl = tl[z0] - PAD; th = th[z0] + PAD
    r1 = (np.arange(nr) / nr)[:, None, None]; r2 = ((np.arange(nr) + 1) / nr)[:, None, None]
    sg = np.linspace(SIGMIN, stop, nsig + 1); s1 = sg[:-1][None, :, None]; s2 = sg[1:][None, :, None]
    k = ks[None, None, :]
    ml, mh = k - r2, k - r1                      # m = k - r'
    m2l = np.minimum(ml * ml, mh * mh); m2h = np.maximum(ml * ml, mh * mh)      # m never straddles 0
    Al, Ah = 1 / (2 * s2 * s2) * (1 - PAD), 1 / (2 * s1 * s1) * (1 + PAD)
    c0 = float(C0)
    xh = m2h * Ah - z0 * z0 * c0 * (1 - PAD)                                   # upper bound on x'
    ccs_min = SIGMIN / stop * (1 - 1e-9)
    al_m1 = np.where(xh < X_CUT, -(E_ALPHA + 2.0**-64 * np.exp(np.minimum(xh, 50.0)) / ccs_min * (1 + PAD)), -1.0)
    al_m1 = np.maximum(al_m1, -1.0); ah_m1 = E_ALPHA
    qa_lo = tl + al_m1 + tl * al_m1 - PAD; qa_hi = th + ah_m1 + abs(th) * ah_m1 + PAD      # tau*alpha - 1 (tau - 1 <= 0)
    qa_lo = np.maximum(qa_lo, -1.0)
    worst = (-1.0, None)
    cs = np.linspace(-dc, dc, nsub + 1); ts = np.linspace(-ds, ds, nsub + 1)
    pairs = [(i, j) for i in range(nsub) for j in range(nsub)] if sub is None else sub
    for i, j in pairs:
        c1, c2, t1, t2 = cs[i], cs[i + 1], ts[j], ts[j + 1]
        Tl, Th = 2 * t1 + t1 * t1, 2 * t2 + t2 * t2          # 2t + t^2, increasing
        Vl, Vh = (1 + t1) ** 2, (1 + t2) ** 2
        a_l, a_h = imul(m2l, m2h, Tl, Th)
        b_l, b_h = imul(2 * ml, 2 * mh, c1, c2)
        cc_l = 0.0 if c1 <= 0 <= c2 else min(c1 * c1, c2 * c2); cc_h = max(c1 * c1, c2 * c2)
        b_l, b_h = imul(b_l + cc_l, b_h + cc_h, Vl, Vh)
        dl, dh = imul(a_l + b_l, a_h + b_h, Al, Ah)
        pad_d = PAD * (np.abs(dl) + np.abs(dh)) + 1e-22; dl -= pad_d; dh += pad_d
        # u = tau*alpha*exp(d) - 1
        ul = (1 + qa_lo) * np.expm1(dl) + qa_lo - PAD * 1e-3; uh = (1 + qa_hi) * np.expm1(dh) + qa_hi + PAD * 1e-3
        ul = np.maximum(ul, -1.0)
        # weights of the exact law on the support: G = exp(-(m+c)^2 (1+t)^2 A)
        el, eh = ml + c1, mh + c2
        strad = (el <= 0) & (eh >= 0)
        e2l = np.where(strad, 0.0, np.minimum(el * el, eh * eh)); e2h = np.maximum(el * el, eh * eh)
        Gl = np.exp(-e2h * Vh * Ah) * (1 - PAD); Gh = np.exp(-e2l * Vl * Al) * (1 + PAD)
        SGl = Gl.sum(-1, keepdims=True); SGh = Gh.sum(-1, keepdims=True)
        wl = Gl / SGh * (1 - PAD); wh = np.minimum(Gh / SGl * (1 + PAD), 1.0)
        Ml = np.minimum(wl * ul, wh * ul).sum(-1, keepdims=True) - PAD * 1e-3
        Mh = np.maximum(wl * uh, wh * uh).sum(-1, keepdims=True) + PAD * 1e-3
        # mass outside the support, relative to the mass on it: both sides, geometric tails
        # |k - r| >= 18 - dc on the first outside point each side; successive ratio <= exp(-(2*17+1)*Vl*Al)
        q = np.exp(-35 * Vl * Al)
        g_out = np.exp(-((18 - abs(dc)) ** 2) * Vl * Al) * 2 / (1 - q)
        out = g_out / SGl * (1 + PAD)
        eh_ = ((uh - Ml) + out * (1 + uh)) / (1 + Ml); el_ = (ul - Mh) / (1 + Mh)
        eh_ = eh_ + PAD * 1e-3 * (1 + np.abs(eh_)); el_ = np.maximum(el_ - PAD * 1e-3 * (1 + np.abs(el_)), -1.0)
        ph = np.maximum(phi_up(el_), phi_up(eh_))
        X = (wh * ph).sum(-1) + (A_ORD - 1) * out[..., 0]
        lnR = X / (A_ORD - 1) * (1 + PAD)
        ix = np.unravel_index(np.argmax(lnR), lnR.shape)
        if lnR[ix] > worst[0]:
            worst = (float(lnR[ix]), {"r_cell": [float(r1[ix[0], 0, 0]), float(r2[ix[0], 0, 0])], "sigma_cell": [float(sg[ix[1]]), float(sg[ix[1] + 1])],
                                      "c_cell": [float(c1), float(c2)], "t_cell": [float(t1), float(t2)]})
    return worst

# ---------- soundness check against the exact law of the code ----------
def exact_lnR(mu_p, sig_p, c, t):
    import samplerz_c as SC
    from math import floor
    s = int(floor(mu_p)); r = mu_p - s; dss = 1 / (2 * sig_p * sig_p); ccs = SIGMIN / sig_p
    P = {}
    for z0 in range(19):
        for b in (0, 1):
            z = b + (2 * b - 1) * z0
            x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * sz.INV_2SIGMA2
            raw = int(x * sz.ILN2); rr = x - raw * sz.LN2
            zc = ((sz.approxexp(rr, ccs) - 1) >> min(raw, 63)) if raw < 64 else 0
            P[z + s] = mp.mpf(PH[z0]) * zc
    tot = sum(P.values()); mu = mp.mpf(mu_p) - mp.mpf(c); sig = mp.mpf(sig_p) / (1 + mp.mpf(t))
    w = lambda z: mp.exp(-(z - mu) ** 2 / (2 * sig ** 2))
    Th = sum(w(z) for z in range(s - 120, s + 122))            # terms beyond are < exp(-1900): below the working precision
    acc = mp.mpf(0)
    for z, p in P.items():
        if p > 0: acc += (p / tot) ** A_ORD / (w(z) / Th) ** (A_ORD - 1)
    return float(mp.log(acc) / (A_ORD - 1)), float(tot / mp.mpf(2) ** 137)

if __name__ == "__main__":
    out = {"order": A_ORD, "target_per_call": TARGET, "pad": PAD,
           "constants": {"E_POLY_ABS": E_POLY_ABS, "E_POLY": E_POLY, "E_X": E_X, "E_R": E_R, "E_ALPHA": E_ALPHA,
                         "tau_minus_1_lo": [float(x) for x in tau_bounds()[0]]}}
    print(json.dumps(out["constants"], indent=1), flush=True)
    rows = []
    def run(dc, ds, **kw):
        stop = SIG_TOP_EXACT * (1 + ds) * (1 + 1e-9)
        b, w = bound(dc, ds, stop, **kw)
        row = {"log2_dc": float(np.log2(dc)) if dc else None, "log2_ds": float(np.log2(ds)) if ds else None, "dc": dc, "ds": ds, "sigma_stop": stop,
               "grid": kw, "lnR_bound": b, "bound/target": b / TARGET, "certified": bool(b <= TARGET), "argmax": w}
        rows.append(row); print(json.dumps(row), flush=True); return b
    mode = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if mode == "scan":
        run(0.0, 0.0, nsub=1)
        for n in (4, 8, 16, 32):
            run(2.0**-23, 2.0**-24, nsub=n)
    G = dict(nr=128, nsig=128, nsub=32)
    if mode == "frontier":
        import math
        def frontier(fc, fs):
            """largest scale e (to 0.01 bit) with bound(fc*e, fs*e) <= TARGET"""
            lo, hi = -26.0, -20.0
            while hi - lo > 0.01:
                mid = (lo + hi) / 2
                if run(fc * 2.0**mid, fs * 2.0**mid, **G) <= TARGET: lo = mid
                else: hi = mid
            return lo
        out["frontier"] = {"centre_only_log2_dc": frontier(1.0, 0.0), "width_only_log2_ds": frontier(0.0, 1.0)}
        e = frontier(SIGMIN, 1 / math.sqrt(2)); out["frontier"]["balanced"] = {"log2_dc": e + math.log2(SIGMIN), "log2_ds": e - 0.5}
        print(json.dumps(out["frontier"]))
    if mode == "spec":
        for dc, ds in ((2.0**-23, 2.0**-24), (2.0**-22.75, 2.0**-23.75), (2.0**-23, 2.0**-23.5), (2.0**-24, 2.0**-25), (2.0**-33.1, 2.0**-43.66)):
            run(dc, ds, **G)
    if mode == "check":
        dc, ds = 2.0**-23, 2.0**-24
        b = run(dc, ds, **G); rng = random.Random(11); mx = (-1, None); n = int(sys.argv[2]) if len(sys.argv) > 2 else 3000; accs = []
        for i in range(n):
            sp = rng.choice([SIGMIN, SIGMIN * (1 + 2**-40), rng.uniform(SIGMIN, 1.31), rng.uniform(SIGMIN, SIG_TOP_EXACT), SIG_TOP_EXACT * (1 + ds)])
            mu = rng.choice([rng.random(), rng.uniform(-50000, 50000), 0.0, 0.25, 0.5, 1 - 2**-30, rng.uniform(0.2, 0.3)])
            c = rng.choice([-dc, dc, rng.uniform(-dc, dc), 0.0]); t = rng.choice([-ds, ds, rng.uniform(-ds, ds), 0.0])
            l, acc = exact_lnR(mu, sp, c, t); accs.append(acc)
            if l > mx[0]: mx = (l, [mu, sp, c, t])
        out["check"] = {"points": n, "bound": b, "largest_exact_lnR": mx[0], "at": mx[1], "exact/bound": mx[0] / b, "sound_on_sample": bool(mx[0] <= b),
                        "accept_rate_min_max": [min(accs), max(accs)]}
        print(json.dumps(out["check"]))
    out["rows"] = rows
    json.dump(out, open(f"certify_c_{mode}.json", "w"), indent=1)
