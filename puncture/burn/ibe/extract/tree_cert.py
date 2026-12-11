#!/usr/bin/env python3
"""Per-key certificate for the basis-dependent part of extraction (IBE_BURN.md 3.8).  No identities are sampled.

Given the exact integer basis (f, g, F, G) and the binary64 LDL tree built by the pinned code
(gram -> fft -> ffldl_fft -> normalize_tree, falcon.py 5145a81), decide by interval arithmetic:
  C1  exact norm test:   max( ||(f,g)||^2 , q^2 * mean_j 1/w_j ) <= T,   T = fl(1.17^2 * q) * (1 - 2^-21)  (a rational),
      w_j = |f(z_j)|^2 + |g(z_j)|^2.  The first quantity is an integer; the second is enclosed.
  C2  for each of the 1,024 binary64 leaf widths s' and the exact width s of the same leaf (the value the same
      algorithm produces in real arithmetic from the integer basis; SIGMA is the binary64 constant):
      SIGMIN <= s' <= STOP   and   |s'/s - 1| <= 2^-24.
A key is certified only if every inequality holds for the whole enclosure.  Also reported (not part of the test):
error of the binary64 gs_norm, range of w, the Babai coefficient k = (F f* + G g*)/(f f* + g g*) and the
cancellation factor kappa_j = G11_j / D11_j = 1 + |k(z_j)|^2 w_j^2 / q^2 of the root LDL step.

Arithmetic: mpmath's interval context (directed rounding) at PREC bits; complex numbers are pairs of intervals.
The reference mirrors the pinned fft / split_fft / ldl_fft / ffldl_fft operation by operation, with the roots
replaced by enclosures of the exact roots of unity that the 15-digit constants in fft_constants.py approximate.
usage: FALCON_PY=... SIGMA_MODE=falcon python3 tree_cert.py seed... [--shift c]   (--shift: replace (F, G) by (F + c f, G + c g))"""
import sys, os, json, math, cmath, time
_a = sys.argv; sys.argv = sys.argv[:1]
import mpmath as mp
from mpmath import iv
import ref_compare as rc
from ref_compare import N, Q, fft, gram, ffldl_fft, eb
from fft_constants import roots_dict
import ntrugen
PREC = 320
iv.prec = PREC; mp.mp.prec = PREC + 40
LO = lambda x: mp.make_mpf(x._mpi_[0]); HI = lambda x: mp.make_mpf(x._mpi_[1])
MAG = lambda x: max(abs(LO(x)), abs(HI(x)))
SIGMIN = 1.298280334344292; STOP = 1.7773; TOL = mp.mpf(2) ** -24
assert eb.SIGMIN == SIGMIN, "run with SIGMA_MODE=falcon"
Tq = iv.mpf(mp.mpf((1.17 ** 2) * Q)) * (1 - iv.mpf(2) ** -21)          # threshold T; (1.17**2)*Q is the binary64 value the pinned test uses

class C:
    __slots__ = ("re", "im")
    def __init__(s, re, im=None): s.re = re if not isinstance(re, int) else iv.mpf(re); s.im = iv.mpf(0) if im is None else im
    def __add__(s, o): return C(s.re + o.re, s.im + o.im)
    def __sub__(s, o): return C(s.re - o.re, s.im - o.im)
    def __mul__(s, o): return C(s.re * o.re - s.im * o.im, s.re * o.im + s.im * o.re)
    def conj(s): return C(s.re, -s.im)
    def half(s): return C(s.re / 2, s.im / 2)
    def n2(s): return s.re * s.re + s.im * s.im
    def rdiv(s, r): return C(s.re / r, s.im / r)

def mkroots():
    R = {}
    for n, ws in roots_dict.items():
        out = []
        for w in ws:
            k = round(cmath.phase(w) * n / math.pi)
            a = iv.pi * k / n; r = C(iv.cos(a), iv.sin(a))
            assert abs(complex(float(LO(r.re)), float(LO(r.im))) - w) < 2**-48 and (k % 2 == 1 or n == 2)
            out.append(r)
        assert len(set(round(cmath.phase(w) * n / math.pi) % (2 * n) for w in ws)) == len(ws)      # distinct exact roots
        R[n] = out
    return R
def ifft_(f, R):
    n = len(f)
    if n > 2:
        f0, f1 = ifft_(f[0::2], R), ifft_(f[1::2], R); w = R[n]; o = [None] * n
        for i in range(n // 2):
            x = w[2*i] * f1[i]; o[2*i] = f0[i] + x; o[2*i+1] = f0[i] - x
        return o
    return [C(iv.mpf(f[0]), iv.mpf(f[1])), C(iv.mpf(f[0]), -iv.mpf(f[1]))]
def split_(f, R):
    n = len(f); w = R[n]
    return [(f[2*i] + f[2*i+1]).half() for i in range(n // 2)], [(f[2*i] - f[2*i+1]).half() * w[2*i].conj() for i in range(n // 2)]
def icoef(F_, R):
    n = len(F_)
    if n > 2:
        a, b = split_(F_, R); a = icoef(a, R); b = icoef(b, R); o = [None] * n; o[0::2] = a; o[1::2] = b; return o
    return [F_[0].re, F_[0].im]
def tree_(d00, g10, d11root, R, leaves, first=True):
    """mirror of ffldl_fft.  d00: real intervals (G00), g10: complex (G10), d11root: G11 (real).  D11 = G11 - |G10|^2 / G00."""
    n = len(d00)
    D11 = [d11root[i] - g10[i].n2() / d00[i] for i in range(n)]
    if n > 2:
        for X in (d00, D11):
            a, b = split_([C(x) for x in X], R)
            a = [x.re for x in a]                                   # self-adjoint: the even part is real (imaginary part is exactly 0)
            tree_(a, [x.conj() for x in b], a, R, leaves, False)    # child Gram [[a, b], [b*, a]]: G10 = b*, G11 = a
    else:
        leaves.extend([d00[0], D11[0]])
    return D11

def run(seed, shift=0, key=None, T=None, out=None):
    """T: the binary64 tree (before normalize_tree) to certify; default: rebuilt from the key.  out: dict receiving the binary64 widths."""
    t0 = time.time(); key = key or rc.getkey(seed); f, g, F, G = [list(map(int, p)) for p in key[:4]]
    if shift: F = [a + shift * b for a, b in zip(F, f)]; G = [a + shift * b for a, b in zip(G, g)]
    res = {"seed": seed, "shift_c": shift, "prec_bits": PREC}
    # exact integer check of the NTRU equation f G - g F = q
    eq = [a - b for a, b in zip(rc.exmul(f, G), rc.exmul(g, F))]
    res["fG-gF=q_exact"] = bool(eq[0] == Q and not any(eq[1:]))
    R = mkroots(); ff, gf, Ff, Gf = [ifft_(p, R) for p in (f, g, F, G)]
    w = [ff[i].n2() + gf[i].n2() for i in range(N)]
    assert all(LO(x) > 0 for x in w)
    I0 = sum(x * x for x in f) + sum(x * x for x in g)
    I1 = sum(iv.mpf(Q) ** 2 / x for x in w) / N
    res["||(f,g)||^2 / T"] = [float(LO(I0 / Tq)), float(HI(I0 / Tq))]; res["q^2 mean(1/w) / T"] = [float(LO(I1 / Tq)), float(HI(I1 / Tq))]
    res["mean(w) vs integer norm, abs enclosure width"] = float(MAG(sum(w) / N - I0))
    c1 = bool(HI(I0 / Tq) <= 1 and HI(I1 / Tq) <= 1); res["C1_exact_norm_test"] = c1
    ntrugen.q = Q; g64 = ntrugen.gs_norm(f, g, Q); ex = I1 if LO(I1) > I0 else (iv.mpf(I0) if HI(I1) < I0 else None)
    res["gs_norm_binary64/T"] = float(mp.mpf(g64) / HI(Tq)); res["pinned_test_passes"] = bool(g64 <= (1.17 ** 2) * Q)
    res["gs_norm_binary64_relerr_log2"] = float(mp.log(MAG(iv.mpf(mp.mpf(g64)) / ex - 1) + mp.mpf(2) ** -300, 2)) if ex is not None else None
    res["w/q min, max"] = [float(min(LO(x) for x in w) / Q), float(max(HI(x) for x in w) / Q)]
    res["w max/min log2"] = float(mp.log(max(HI(x) for x in w) / min(LO(x) for x in w), 2))
    # root Gram entries
    g10 = [Gf[i] * gf[i].conj() + Ff[i] * ff[i].conj() for i in range(N)]
    g11 = [Gf[i].n2() + Ff[i].n2() for i in range(N)]
    kf = [g10[i].rdiv(w[i]) for i in range(N)]; kc = icoef(kf, R)
    res["Babai k: max |coefficient|"] = float(max(MAG(x) for x in kc)); res["Babai k: max |k(z_j)|"] = float(mp.sqrt(max(HI(x.n2()) for x in kf)))
    kap = [g11[i] * w[i] / iv.mpf(Q) ** 2 for i in range(N)]
    res["kappa max log2"] = float(mp.log(max(HI(x) for x in kap), 2))
    leaves = []; D11 = tree_(w, g10, g11, R, leaves)
    res["root D11 vs q^2/w: max rel enclosure"] = float(max(MAG(D11[i] * w[i] / iv.mpf(Q) ** 2 - 1) for i in range(N)))
    res["leaf enclosure rel width max log2"] = float(mp.log(max((HI(x) - LO(x)) / LO(x) for x in leaves) + mp.mpf(2) ** -400, 2))
    # binary64 tree, pinned code
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]
    T = T or ffldl_fft([[fft(e) for e in row] for row in gram(B)]); l64 = []
    def walk(t):
        if len(t) == 3: walk(t[1]); walk(t[2])
        else: l64.append(t[0].real)
    walk(T); assert len(l64) == len(leaves) == N
    SIG = iv.mpf(mp.mpf(eb.SIGMA)); worst = mp.mpf(0); wl = mp.mpf(0); s64 = []
    for a, b in zip(l64, leaves):
        if not a > 0: worst = mp.inf; s64.append(float("nan")); continue
        s = SIG / iv.sqrt(b); sp = eb.SIGMA / math.sqrt(a); s64.append(sp)
        worst = max(worst, MAG(iv.mpf(mp.mpf(sp)) / s - 1)); wl = max(wl, MAG(iv.mpf(mp.mpf(a)) / b - 1))
    res["binary64 leaf (squared norm) relerr max log2"] = float(mp.log(wl, 2)) if wl else None
    res["binary64 width relerr max log2"] = float(mp.log(worst, 2)) if worst and worst != mp.inf else None
    res["min width - SIGMIN"] = min(s64) - SIGMIN; res["STOP - max width"] = STOP - max(s64)
    c2 = bool(worst <= TOL and all(SIGMIN <= x <= STOP for x in s64)); res["C2_tree_test"] = c2
    if out is not None: out["s64"] = s64
    res["certified"] = c1 and c2 and res["fG-gF=q_exact"]; res["seconds"] = time.time() - t0
    return res

if __name__ == "__main__":
    shift = 0
    if "--shift" in _a: i = _a.index("--shift"); shift = int(_a[i + 1]); _a = _a[:i] + _a[i + 2:]
    out = [run(int(s), shift) for s in _a[1:]]
    print(json.dumps(out, indent=1))
