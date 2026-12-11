#!/usr/bin/env python3
"""Certificate for SamplerZ revision C-1 (samplerz_c.py):  an upper bound on  ln R_513(P_C || D_{Z,mu,sigma})
per call, valid for EVERY input and perturbation in the box of the theorem below.  Derivation and the
operation-level error lemmas: IBE_BURN.md 3.7.

THEOREM BOX (identical in the document and here):
  binary64 inputs mu' (|mu'| < 2^52) and sigma' with  SIGMIN <= sigma' <= STOP = 1.7773 (the binary64 values below);
  ideal centre mu and width sigma (reals) with  |mu' - mu| <= DC = 2^-23  and  |sigma'/sigma - 1| <= DS = 2^-24.
The sampler works with s = floor(mu') and r_f = fl(mu' - s) in the CLOSED interval [0, 1], |r_f - (mu' - s)| <= 2^-54
(Lemma F).  The checker therefore takes r_f in [0, 1] and c = (s + r_f) - mu with |c| <= DC + 2^-54.

ARITHMETIC.  Every real quantity is enclosed by an interval [lo, hi] of binary64 numbers.  The only properties of
the machine arithmetic used are: IEEE-754 binary64 +, -, *, / are correctly rounded (round to nearest), so the
exact result lies between nextafter(result, -inf) and nextafter(result, +inf); comparisons, min, max, abs,
negation and multiplication by 2 are exact.  No library exp/log/pow and no numpy reductions (np.sum) are used on
enclosed quantities: exp and expm1 are Taylor polynomials with an explicit remainder, sums are explicit loops.
Constants that need transcendental functions (tau_k, ln 2, the polynomial error) come from mpmath.iv (directed
rounding at 200 bits) and are widened outward when converted to binary64.
usage: FALCON_PY=... python3 cert_c1.py [nr nsig nsub nproc]      (default 128 128 16 8)"""
import sys, os, json, math, time
from fractions import Fraction as F
from multiprocessing import Pool
import numpy as np, mpmath as mp
from mpmath import iv
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import samplerz as sz
iv.prec = 200; mp.mp.prec = 300
INF = float("inf")
dn = lambda x: np.nextafter(x, -INF)
up = lambda x: np.nextafter(x, INF)

class I:
    """interval with outward rounding; lo, hi are numpy arrays (or scalars) of binary64"""
    __slots__ = ("lo", "hi")
    def __init__(s, lo, hi=None):
        s.lo = np.asarray(lo, dtype=np.float64); s.hi = s.lo if hi is None else np.asarray(hi, dtype=np.float64)
    @staticmethod
    def of(x): return x if isinstance(x, I) else I(x)
    def __add__(s, o): o = I.of(o); return I(dn(s.lo + o.lo), up(s.hi + o.hi))
    __radd__ = __add__
    def __neg__(s): return I(-s.hi, -s.lo)
    def __sub__(s, o): o = I.of(o); return I(dn(s.lo - o.hi), up(s.hi - o.lo))
    def __rsub__(s, o): return I.of(o) - s
    def __mul__(s, o):
        o = I.of(o); a = s.lo * o.lo; b = s.lo * o.hi; c = s.hi * o.lo; d = s.hi * o.hi
        return I(dn(np.minimum(np.minimum(a, b), np.minimum(c, d))), up(np.maximum(np.maximum(a, b), np.maximum(c, d))))
    __rmul__ = __mul__
    def __truediv__(s, o):
        o = I.of(o); assert np.all(o.lo > 0), "division by an interval not strictly positive"
        a = s.lo / o.lo; b = s.lo / o.hi; c = s.hi / o.lo; d = s.hi / o.hi
        return I(dn(np.minimum(np.minimum(a, b), np.minimum(c, d))), up(np.maximum(np.maximum(a, b), np.maximum(c, d))))
    def sq(s):
        a = s.lo * s.lo; b = s.hi * s.hi; strad = (s.lo <= 0) & (s.hi >= 0)
        return I(np.where(strad, 0.0, dn(np.minimum(a, b))), up(np.maximum(a, b)))
    def mag(s): return np.maximum(np.abs(s.lo), np.abs(s.hi))
    def hull(s, o): return I(np.minimum(s.lo, o.lo), np.maximum(s.hi, o.hi))

NT = 18
def _taylor(y, one):
    """enclosure of sum_{i=one}^{NT} y^i / i!  (one = 0: exp, one = 1: expm1), |y| <= 1/2, without the remainder"""
    acc = I(1.0) + y / float(NT)
    for i in range(NT - 1, 1, -1): acc = I(1.0) + (y / float(i)) * acc
    return I(1.0) + y * acc if one == 0 else y * acc
REM = 1e-22          # sum_{i > NT} |y|^i / i! <= |y| (1/2)^18 / 19! * 1.03 ; with the factor e^(1/2) this is below |y| * 5.3e-23 (and below 2.7e-23 absolutely) for |y| <= 1/2
def iexpm1(x):
    assert np.all(x.mag() <= 0.5), "expm1 argument outside [-1/2, 1/2]"
    e = _taylor(x, 1); rem = up(x.mag() * REM); return I(dn(e.lo - rem), up(e.hi + rem))
KSQ = 8
def _pexp(x):
    """enclosure of exp at the points of the array x, |x| <= 128: Taylor at x/256, then 8 squarings"""
    assert np.all(np.abs(x) <= 128.0), "exp argument outside [-128, 128]"
    y = I(x) / 256.0; e = _taylor(y, 0); e = I(dn(e.lo - REM), up(e.hi + REM))
    for _ in range(KSQ): e = e.sq()
    return e
def iexp(x): return I(_pexp(x.lo).lo, _pexp(x.hi).hi)      # exp is increasing

# ---------------- constants ----------------
A_ORD = 513
SIGMIN = 1.298280334344292
STOP = 1.7773
DC = 2.0**-23; DS = 2.0**-24
C_MAX = float(up(DC + 2.0**-54))
CALLS = 131068 * 2048
TARGET = 2.0**-8 / CALLS
U = 2.0**-53
LO = lambda x: mp.make_mpf(x._mpi_[0]); HI = lambda x: mp.make_mpf(x._mpi_[1])
def f_dn(x):                     # binary64 <= mpf x
    f = float(x); return f if mp.mpf(f) <= x else float(np.nextafter(f, -INF))
def f_up(x):
    f = float(x); return f if mp.mpf(f) >= x else float(np.nextafter(f, INF))
def iv2I(x): return I(f_dn(LO(x)), f_up(HI(x)))

R = sz.RCDT
PH = [2**72 - R[0]] + [R[k-1] - (R[k] if k < len(R) else 0) for k in range(1, len(R) + 1)]
assert sum(PH) == 2**72 and all(p > 0 for p in PH) and len(PH) == 19
C0 = F(sz.INV_2SIGMA2)           # the binary64 constant, as an exact rational
C0f = float(sz.INV_2SIGMA2)

def constants():
    c0 = iv.mpf(C0.numerator) / iv.mpf(C0.denominator)
    tau = [iv.mpf(PH[k]) * iv.exp(k * k * c0) / iv.mpf(PH[0]) - 1 for k in range(19)]      # tau_k / tau_0 - 1
    ln2 = iv.log(iv.mpf(2))
    dLN2 = max(abs(LO(iv.mpf(F(sz.LN2).numerator) / iv.mpf(F(sz.LN2).denominator) - ln2)), abs(HI(iv.mpf(F(sz.LN2).numerator) / iv.mpf(F(sz.LN2).denominator) - ln2)))
    iln2 = iv.mpf(F(sz.ILN2).numerator) / iv.mpf(F(sz.ILN2).denominator)
    u = iv.mpf(2) ** -53
    # Lemma X: |x_fp - x'| <= E_X.   x1 = fl(fl(pow(fl(z - r), 2)) * dss), dss = fl(1/fl(fl(2*sigma)*sigma)), x2 = fl(z0^2 * c0), x = fl(x1 - x2)
    # relative factors: (z - r): 1+u ; squared: (1+u)^2 ; pow: 1+2u (within 1 ulp) ; dss: (1+u)^2 ; product: 1+u
    g1 = (1 + u) ** 2 * (1 + 2 * u) * (1 + u) ** 2 * (1 + u) - 1
    X1 = iv.mpf(19) ** 2 / (2 * iv.mpf(F(SIGMIN).numerator) / iv.mpf(F(SIGMIN).denominator) * iv.mpf(F(SIGMIN).numerator) / iv.mpf(F(SIGMIN).denominator))   # |m| <= 19, sigma' >= SIGMIN
    X2 = 324 * c0
    e1 = g1 * X1; e2 = u * X2
    E_X = e1 + e2 + u * (X1 + e1 + X2 + e2) + iv.mpf(2) ** -1000        # last term: underflow of (z - r)^2 when r is subnormal
    # Lemma R: s <= 63:  r_fp = fl(x_fp - fl(s * LN2)) = x_fp - s ln 2 + e,  |e| <= E_R
    E_R = 63 * iv.mpf(dLN2) + u * 63 * iv.mpf(F(sz.LN2).numerator) / iv.mpf(F(sz.LN2).denominator) + u * (iv.mpf(1))   # |r_fp| <= 1 checked below
    # range of r_fp when s = trunc(fl(x_fp * ILN2)) <= 63 and x_fp >= 0:   x_fp in [s/(ILN2(1+u)), (s+1)/(ILN2(1-u)))
    LN2r = iv.mpf(F(sz.LN2).numerator) / iv.mpf(F(sz.LN2).denominator)
    r_lo = min(LO(iv.mpf(s) / (iln2 * (1 + u)) - iv.mpf(s) * LN2r) for s in range(64)) - HI(E_R)
    r_hi = max(HI(iv.mpf(s + 1) / (iln2 * (1 - u)) - iv.mpf(s) * LN2r) for s in range(64)) + HI(E_R)
    dom_lo = -mp.mpf(2) ** -30; dom_hi = HI(ln2) + mp.mpf(2) ** -30
    assert dom_lo <= r_lo and r_hi <= dom_hi and r_hi < 1 and r_lo > -1, "r_fp leaves the polynomial domain"
    # Lemma P: sup over the domain of |p(rho) - exp(-rho)|, p the real polynomial of approxexp
    Cs = sz.C
    d = [iv.mpf(Cs[12 - i]) / 2**63 * (-1)**i - (-1)**i / iv.mpf(mp.factorial(i)) for i in range(13)]
    n = 4096; worst = mp.mpf(0)
    for j in range(n):
        a = dom_lo + (dom_hi - dom_lo) * j / n; b = dom_lo + (dom_hi - dom_lo) * (j + 1) / n
        x = iv.mpf([a - mp.mpf(10) ** -40, b + mp.mpf(10) ** -40]); acc = iv.mpf(0)
        for i in range(12, -1, -1): acc = acc * x + d[i]
        worst = max(worst, abs(LO(acc)), abs(HI(acc)))
    E_P = worst + dom_hi ** 13 / mp.factorial(13) * mp.exp(mp.mpf(2) ** -30) * (1 + mp.mpf(10) ** -30)
    # Lemma A (integer truncations in approxexp): |y_12 - 2^63 p(rho)| <= HOR, with |E_{i+1}| <= rho_max |E_i| + 1 + 2^-63 y_i,  y_i <= 2^63 (1 + 2^-29)
    HOR = (2 + mp.mpf(2) ** -29) / (1 - dom_hi)
    inv_exp = HI(iv.exp(iv.mpf(dom_hi)))                       # 1 / exp(-rho) <= this
    rel = (E_P + HOR / mp.mpf(2) ** 63) * inv_exp                # relative error of y_12/2^63 against exp(-rho)
    assert rel < mp.mpf(10) ** -10
    ex = HI(E_X) + HI(E_R)
    rel = rel * (1 + mp.mpf(10) ** -30)                         # mpf arithmetic at 300 bits, not directed: inflate
    a_hi = HI(iv.exp(iv.mpf(ex))) * (1 + rel) - 1 + mp.mpf(10) ** -40                # alpha - 1 <= a_hi
    a_lo = LO(iv.exp(iv.mpf(-ex))) * (1 - rel) - 1 - mp.mpf(10) ** -40               # alpha - 1 >= a_lo - 2^-62 exp(x') / ccs_eff   (shift <= 63)
    ccs_min = LO(iv.mpf(F(SIGMIN).numerator) / iv.mpf(F(SIGMIN).denominator) / (iv.mpf(F(STOP).numerator) / iv.mpf(F(STOP).denominator)) * (1 - u)) - mp.mpf(2) ** -63
    # x' < X_CUT  =>  fl(x_fp * ILN2) < 64  (raw shift <= 63 for certain)
    X_CUT = 63 * LO(ln2) - mp.mpf(10) ** -6
    assert HI(iv.mpf(X_CUT + HI(E_X)) * iln2 * (1 + u)) < 64
    return {"tau_m1": [iv2I(t) for t in tau], "a_hi": f_up(a_hi), "a_lo": f_dn(a_lo), "ccs_min": f_dn(ccs_min), "X_CUT": f_dn(X_CUT),
            "report": {"E_X": float(HI(E_X)), "E_R": float(HI(E_R)), "E_P_abs": float(E_P), "horner_units_2^-63": float(HOR), "alpha_minus_1_hi": f_up(a_hi),
                       "alpha_minus_1_lo_before_floor_term": f_dn(a_lo), "ccs_min": f_dn(ccs_min), "X_CUT": f_dn(X_CUT), "r_fp_range": [float(r_lo), float(r_hi)],
                       "abs(LN2 - ln 2)": float(dLN2), "tau_minus_1": [[f_dn(LO(t)), f_up(HI(t))] for t in tau]}}

def isum(x):
    """sum over the last axis by explicit outward-rounded additions"""
    acc = I(x.lo[..., 0:1], x.hi[..., 0:1])
    for j in range(1, x.lo.shape[-1]): acc = acc + I(x.lo[..., j:j+1], x.hi[..., j:j+1])
    return acc

def phi_up(e_hi_abs, e_pos):
    """phi(e) = (1+e)^a - 1 - a e <= (a(a-1)/2) e^2 (1 + max(e,0))^(a-2) <= (a(a-1)/2) e^2 exp((a-2) max(e,0))   (Lagrange remainder)"""
    a = A_ORD
    g = iexp(I(float(a - 2)) * I(np.minimum(e_pos, 0.2)))          # e_pos <= 0.2 asserted by caller
    return (I(a * (a - 1) / 2.0) * I(e_hi_abs).sq() * I(g.hi)).hi

def cells(args):
    """bound over all (r_f, sigma') cells for a list of (c, t) sub-boxes; returns max and where"""
    nr, nsig, nsub, pairs, K = args
    ks = np.arange(-18, 20); z0 = np.where(ks >= 1, ks - 1, -ks)
    tm1 = I(np.array([K["tau_m1"][z].lo for z in z0]), np.array([K["tau_m1"][z].hi for z in z0]))
    rg = np.linspace(0.0, 1.0, nr + 1); assert rg[0] == 0.0 and rg[-1] == 1.0
    sg = np.linspace(SIGMIN, STOP, nsig + 1); assert sg[0] == SIGMIN and sg[-1] == STOP
    r = I(rg[:-1][:, None, None], rg[1:][:, None, None]); sig = I(sg[:-1][None, :, None], sg[1:][None, :, None])
    m = I(ks[None, None, :].astype(np.float64)) - r                 # m = k - r_f ; never straddles 0 in its interior
    A = I(1.0) / (I(2.0) * sig.sq())                                # 1 / (2 sigma'^2)
    m2 = m.sq()
    xp = m2 * A - I(z0.astype(np.float64) ** 2) * I(dn(C0f), up(C0f))   # x' (z0^2 exact; c0 enclosed, it is exact anyway)
    # alpha - 1
    cut = xp.hi < K["X_CUT"]
    ex = iexp(I(np.minimum(xp.hi, 60.0)))
    fl_term = (I(2.0**-62) * I(ex.hi) / K["ccs_min"]).hi          # the two floors and the -1: at most 3 units of 2^-64, relative to ccs exp(-x') (1 - 1e-10)
    al_lo = np.where(cut, np.maximum(dn(K["a_lo"] - fl_term), -1.0), -1.0)
    am1 = I(al_lo, np.full_like(al_lo, K["a_hi"]))
    qa = tm1 + am1 + tm1 * am1                                      # tau*alpha - 1
    qa = I(np.maximum(qa.lo, -1.0), qa.hi)
    cs = np.linspace(-C_MAX, C_MAX, nsub + 1); ts = np.linspace(-DS, DS, nsub + 1)
    assert cs[0] == -C_MAX and cs[-1] == C_MAX and ts[0] == -DS and ts[-1] == DS
    best = (-1.0, None); bad = None
    for (i, j) in pairs:
        c = I(cs[i], cs[i + 1]); t = I(ts[j], ts[j + 1])
        V = (I(1.0) + t).sq()                                       # (1+t)^2
        T = I(2.0) * t + t.sq()                                     # 2t + t^2
        d = (m2 * T + (I(2.0) * m * c + c.sq()) * V) * A            # d_k = ((m+c)^2 (1+t)^2 - m^2) A
        u = (I(1.0) + qa) * iexpm1(d) + qa                          # q_k - 1
        u = I(np.maximum(u.lo, -1.0), u.hi)
        G = iexp(-((m + c).sq() * V * A))                           # ideal weights on the 38 points
        SG = isum(G)
        w = I((I(G.lo) / I(SG.hi)).lo, np.minimum((I(G.hi) / I(SG.lo)).hi, 1.0))
        M = isum(I(np.minimum(dn(w.lo * u.lo), dn(w.hi * u.lo)), np.maximum(up(w.lo * u.hi), up(w.hi * u.hi))))
        # ideal mass off the support / mass on it: first outside points at distance >= 19 - C_MAX, successive ratio <= exp(-37 V A)
        VA = V * A
        q = iexp(I(-37.0) * I(VA.lo)).hi
        first = iexp(-(I(19.0) - I(C_MAX)).sq() * I(VA.lo)).hi
        out = (I(2.0) * I(first) / (I(1.0) - I(q)) / I(SG.lo)).hi
        den = I(1.0) + M
        if not np.all(den.lo > 0): bad = ("1 + M not positive", i, j); break
        eps = (u - M + I(0.0, out) * (I(1.0) + u)) / den
        elo = np.maximum(eps.lo, -1.0); ehi = eps.hi
        if not np.all(ehi <= 0.2): bad = ("eps_hi above 0.2", i, j); break
        ph = phi_up(np.maximum(np.abs(elo), np.abs(ehi)), np.maximum(ehi, 0.0))
        X = isum(I(w.hi) * I(ph)).hi[..., 0] ; X = (I(X) + I(float(A_ORD - 1)) * I(out[..., 0])).hi
        lnR = (I(X) / float(A_ORD - 1)).hi
        if not np.all(np.isfinite(lnR)): bad = ("non-finite bound", i, j); break
        ix = np.unravel_index(np.argmax(lnR), lnR.shape)
        if lnR[ix] > best[0]:
            best = (float(lnR[ix]), {"r_f_cell": [float(rg[ix[0]]), float(rg[ix[0] + 1])], "sigma'_cell": [float(sg[ix[1]]), float(sg[ix[1] + 1])],
                                     "c_cell": [float(cs[i]), float(cs[i + 1])], "t_cell": [float(ts[j]), float(ts[j + 1])]})
    return best, bad

def selftest():
    """interval primitives against mpmath at 300 bits on random points"""
    rng = np.random.default_rng(1)
    x = rng.uniform(-128, 128, 20000); e = _pexp(x)
    ok = all(mp.mpf(float(l)) <= mp.exp(mp.mpf(float(v))) <= mp.mpf(float(h)) for v, l, h in zip(x, e.lo, e.hi))
    w = max(float(h / l - 1) for l, h in zip(e.lo, e.hi))
    y = np.concatenate([rng.uniform(-0.5, 0.5, 5000), rng.uniform(-1e-6, 1e-6, 5000), [0.0, 1e-300, -1e-300]]); f = iexpm1(I(y))
    ok2 = all(mp.mpf(float(l)) <= mp.expm1(mp.mpf(float(v))) <= mp.mpf(float(h)) for v, l, h in zip(y, f.lo, f.hi))
    a = rng.uniform(-3, 3, 5000); b = rng.uniform(0.1, 3, 5000); p = I(a) * I(b); qd = I(a) / I(b); sm = I(a) + I(b)
    ok3 = all(mp.mpf(float(l)) <= mp.mpf(float(u_)) * mp.mpf(float(v)) <= mp.mpf(float(h)) for u_, v, l, h in zip(a, b, p.lo, p.hi)) and \
          all(mp.mpf(float(l)) <= mp.mpf(float(u_)) / mp.mpf(float(v)) <= mp.mpf(float(h)) for u_, v, l, h in zip(a, b, qd.lo, qd.hi)) and \
          all(mp.mpf(float(l)) <= mp.mpf(float(u_)) + mp.mpf(float(v)) <= mp.mpf(float(h)) for u_, v, l, h in zip(a, b, sm.lo, sm.hi))
    return {"exp_encloses": bool(ok), "exp_max_relative_width": w, "expm1_encloses": bool(ok2), "mul_div_add_enclose": bool(ok3)}

if __name__ == "__main__":
    nr, nsig, nsub, nproc = [int(v) for v in sys.argv[1:5]] if len(sys.argv) >= 5 else (128, 128, 16, 8)
    t0 = time.time(); K = constants(); st = selftest(); assert all(v for k, v in st.items() if k.endswith("enclose") or k.endswith("encloses"))
    pairs = [(i, j) for i in range(nsub) for j in range(nsub)]
    chunks = [pairs[i::nproc] for i in range(nproc)]
    with Pool(nproc) as p: res = p.map(cells, [(nr, nsig, nsub, ch, K) for ch in chunks])
    bad = [b for _, b in res if b]
    best = max((r for r, _ in res), key=lambda r: r[0])
    out = {"sampler": "samplerz_c.py revision C-1", "order": A_ORD,
           "box": {"SIGMIN": SIGMIN, "STOP": STOP, "DC": DC, "DS": DS, "r_f": [0.0, 1.0], "|c| <=": C_MAX},
           "grid": {"r_f_cells": nr, "sigma_cells": nsig, "c_cells": nsub, "t_cells": nsub},
           "constants": K["report"], "selftest": st, "enclosure_failures": bad}
    if not bad:
        b = best[0]; pool = (I(b) * float(CALLS)).hi
        out.update({"lnR_513_per_call_upper_bound": b, "attained_in_cell": best[1], "target_per_call": TARGET, "certified": bool(b <= TARGET),
                    "calls_in_pool": CALLS, "pool_lnR_upper_bound": float(pool), "pool_budget": 2.0**-8,
                    "pool_budget_left": float(dn(2.0**-8 - pool)), "pool_budget_left_log2": math.log2(float(dn(2.0**-8 - pool))),
                    "fraction_of_budget_used": float(pool) / 2.0**-8})
    out["seconds"] = time.time() - t0
    print(json.dumps(out, indent=1)); json.dump(out, open(f"cert_c1_{nr}_{nsig}_{nsub}.json", "w"), indent=1)
