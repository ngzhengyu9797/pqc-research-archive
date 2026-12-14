#!/usr/bin/env python3
"""Per-key bound on the binary64 centre error of ffsampling_fft, over ALL targets and ALL integer histories
reachable under sampler revision C-1 (IBE_BURN.md 3.9).  No identity is sampled by the checker.

For a key that passed tree_cert.py (C0-C2) it computes an upper bound B on
    max over targets, histories and the 2,048 calls of |mu' - mu|,
mu' = centre the pinned binary64 code passes to SamplerZ, mu = centre of the exact recursion (exact roots, exact
tree of the same integer basis, exact target) evaluated on the same preceding integers; and a bound on |mu'|.
C3 (centre test): B <= 2^-23 and |mu'| < 2^52.   The derivation of every term is in IBE_BURN.md 3.9.

Two target computations are bounded:
  pinned   t = (fft(c) * fft(-F) / q, -fft(c) * fft(-f) / q), c any vector in [0, q)^N   (extract_bench.py)
  reduced  t = (fft(u0) / q, fft(u1) / q), u0 = (-c F) mods q, u1 = (c f) mods q computed in exact integer
           arithmetic, coefficients in [-q/2, q/2]   (proposed extraction revision E-1)
Rounding model: IEEE binary64, round to nearest; complex product |fl(xy) - xy| <= sqrt(5) u |xy| when no real
product underflows.  Underflow: a real product or quotient whose result is below 2^-1022 has an extra absolute
error of at most 2^-1075 (sums and differences are exact there), so each complex operation gains at most 2^-1011
in modulus (corrected after the second review: not 2^-1073, the sqrt(5) u theorem is not per-operation); ETA = 2^-1000
is added to every error term below and covers all such contributions (per term at most 75 * 1.01 * 2^-1011 < 2^-1004
at its point of creation, both children of every merge counted; IBE_BURN.md 3.10b).  The 75 is for the ten merge
levels of N = 1024; when this file is loaded with N = 2048 (n2048.py) there are eleven levels and the same recursion
gives 107 in place of 75 (sum_{j<11} (sqrt(2)(1 + 2^-49))^j = 106.84..., pilot_budget.py), still < 2^-1004 < ETA.  st["maxabs"] bounds NORMS.
Revision 2 (3.10): every quantity of the bound recursion, the constants c(n), rho(n) and the comparisons with the
tolerance are evaluated in mpmath interval arithmetic (outward rounding); the reported bound is an upper endpoint.
usage: FALCON_PY=... SIGMA_MODE=falcon python3 centre_cert.py seed... [--test]"""
import sys, json, math, time
_a = sys.argv; sys.argv = sys.argv[:1]
import mpmath as mp
from mpmath import iv
import tree_cert as tc
from tree_cert import C, LO, HI, MAG, N, Q, rc, fft, gram, ffldl_fft, roots_dict
M = mp.mpf; IV = iv.mpf; U = IV(2) ** -53; S5 = iv.sqrt(5); SLK = 1 + IV(2) ** -40; ETA = IV(2) ** -1000
TOL = M(2) ** -23; RHO = 19 + IV(2) ** -20          # |z - mu'| <= 19 (C-1 support), plus the centre error (checked <= 2^-20 at the end)

def cabs_hi(x): return IV(HI(iv.sqrt(x.n2())))
def imin(a, b): return a if HI(a) <= HI(b) else b
def hmax(a, *xs): return max([a] + [HI(x) for x in xs])
def cdiff_hi(z, x):
    """upper bound of |z - x|, z a binary64 complex, x an interval complex"""
    return IV(HI(iv.sqrt((iv.mpf(M(z.real)) - x.re) ** 2 + (iv.mpf(M(z.imag)) - x.im) ** 2)))

def exact_tree(d00, g10, g11, R, T64):
    """interval mirror of ffldl_fft, returning per-node statistics; T64 is the stored binary64 node."""
    n = len(d00); l = [g10[i].rdiv(d00[i]) for i in range(n)]
    D11 = [g11[i] - g10[i].n2() / d00[i] for i in range(n)]
    nd = {"n": n, "L": IV(max(HI(cabs_hi(x)) for x in l)), "Lp": IV(max(M(abs(z)) for z in T64[0])) * SLK,   # abs() is a rounded hypot; SLK covers it
          "dL": IV(max(HI(cdiff_hi(T64[0][i], l[i])) for i in range(n))),
          "minD11": IV(min(LO(x) for x in D11)), "lam": [IV(max(HI(x) for x in d00)), IV(max(HI(x) for x in D11))]}
    assert LO(nd["minD11"]) > 0
    if n > 2:
        nd["ch"] = []; nd["leaves"] = []
        for X, sub in ((d00, T64[1]), (D11, T64[2])):
            a, b = tc.split_([C(x) for x in X], R); a = [x.re for x in a]
            c = exact_tree(a, [x.conj() for x in b], a, R, sub); nd["ch"].append(c); nd["leaves"].append(c["leaves"][0] + c["leaves"][1])
    else:
        nd["ch"] = None; nd["leaves"] = [[d00[0]], [D11[0]]]
    return nd

def consts():
    """eps_w(n): largest |w' - w| over the binary64 root table of size n; c(n) per split/merge; rho(n) for a merge cascade."""
    R = tc.mkroots(); eps = {}
    for n, ws in roots_dict.items(): eps[n] = IV(max(HI(cdiff_hi(ws[i], R[n][i])) for i in range(len(ws))))
    assert list(roots_dict[2]) == [1j, -1j]; eps[2] = IV(0)          # i and -i are exact; products with them are exact
    c = {n: ((eps[n] + (1 + S5) * U) * SLK if n > 2 else U * SLK) for n in eps}
    rho = {2: IV(0)}; n = 4
    while n <= N: rho[n] = (1 + rho[n // 2]) * (1 + c[n]) - 1; n *= 2
    return R, eps, c, rho

def bound(nd, T0, T1, E0, E1, acc, c, rho, st):
    """T: bounds on the norms of the exact inputs t0, t1; E: bounds on the norms of the errors of the computed inputs
    (crude recursion); acc: bound on the centre error at every leaf below from all errors present in the inputs."""
    n = nd["n"]; cs = c[n]; last = nd["ch"] is None
    S1 = 2 * sum(IV(HI(x)) for x in nd["leaves"][1]); R1 = RHO * iv.sqrt(S1 / nd["minD11"])        # ||t1 - z1||
    g = [IV(1), IV(1)] if last else [iv.sqrt(nd["lam"][k] / IV(min(LO(x) for x in nd["leaves"][k]))) for k in (0, 1)]
    # second half first
    inj1 = cs * (T1 + E1) + ETA; Ea = E1 + inj1; acc1 = imin(acc + g[1] * inj1, g[1] * Ea)
    # z1 assembled by the merges, residual, product with the stored L10, sum
    Z1 = T1 + R1; Ez = rho[n] * Z1 + ETA; Lp = nd["Lp"]; dL = nd["dL"]; mr = R1 + E1 + Ez
    T0b = T0 + nd["L"] * R1
    Ep = Lp * (E1 + Ez + U * mr) + dL * R1 + S5 * U * Lp * (1 + U) * mr + ETA
    E0b = E0 + Ep + U * (T0b + E0 + Ep)
    om = dL * (E1 + R1) + Lp * Ez + U * Lp * mr + S5 * U * Lp * (1 + U) * mr + U * (T0b + E0 + Ep) + ETA
    inj0 = om + cs * (T0b + E0b) + ETA; Ea0 = E0b + cs * (T0b + E0b) + ETA; acc0 = imin(acc + g[0] * inj0, g[0] * Ea0)
    st["maxabs"] = hmax(st["maxabs"], T0b + E0b, Z1 + Ez, T1 + E1, T0 + E0)
    terms = {"split of t1": g[1] * inj1, "L10 * (error of merged z1)": g[0] * Lp * Ez, "stored L10 error * residual": g[0] * dL * (E1 + R1),
             "rounding of (t1 - z1) * L10": g[0] * (U + S5 * U * (1 + U)) * Lp * mr, "rounding of t0 + product": g[0] * U * (T0b + E0 + Ep),
             "split of t0b": g[0] * cs * (T0b + E0b)}
    for k, v in terms.items():
        key = (n, k)
        if HI(v) > st["terms"].get(key, 0): st["terms"][key] = HI(v)
    if last:
        for a, T in ((acc1, T1), (acc0, T0b)):
            st["leaf"] = hmax(st["leaf"], a); st["mu"] = hmax(st["mu"], T + a)
        return
    bound(nd["ch"][1], T1, T1, Ea, Ea, acc1, c, rho, st)
    bound(nd["ch"][0], T0b, T0b, Ea0, Ea0, acc0, c, rho, st)

def lg(x):
    x = HI(x) if hasattr(x, '_mpi_') else x
    return float(mp.log(x, 2)) if x > 0 else None
def fl_(x): return float(HI(x) if hasattr(x, '_mpi_') else x)

def certify(seed, key=None, B64=None, T64=None):
    """T64: the binary64 tree (before normalize_tree) that extraction will use; B64 only enters the pinned-target bound."""
    t_ = time.time(); key = key or rc.getkey(seed); f, g, F, G = [list(map(int, p)) for p in key[:4]]
    R, eps, c, rho = consts()
    ff, gf, Ff, Gf = [tc.ifft_(p, R) for p in (f, g, F, G)]
    w = [ff[i].n2() + gf[i].n2() for i in range(N)]
    g10 = [Gf[i] * gf[i].conj() + Ff[i] * ff[i].conj() for i in range(N)]; g11 = [Gf[i].n2() + Ff[i].n2() for i in range(N)]
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]
    B64 = B64 or [[fft(e) for e in row] for row in B]; T64 = T64 or ffldl_fft([[fft(e) for e in row] for row in gram(B)])
    nd = exact_tree(w, g10, g11, R, T64)
    lamroot = IV(max(HI(w[i] + g11[i]) for i in range(N))); minleaf = IV(min(LO(x) for x in nd["leaves"][0] + nd["leaves"][1]))
    groot = iv.sqrt(lamroot / minleaf)
    fmax = IV(max(HI(cabs_hi(x)) for x in ff)); Fmax = IV(max(HI(cabs_hi(x)) for x in Ff))
    db = IV(max(HI(cdiff_hi(-B64[0][1][i], ff[i])) for i in range(N))); dd = IV(max(HI(cdiff_hi(-B64[1][1][i], Ff[i])) for i in range(N)))
    res = {"seed": seed, "eps_w max / u": fl_(max(HI(x) for x in eps.values()) / M(2) ** -53), "c(1024) / u": fl_(c[N] / U), "rho(1024) / u": fl_(rho[N] / U),
           "root: max |L10|": fl_(nd["L"]), "root: max |L10' - L10| log2": lg(nd["dL"]), "gain root": fl_(groot),
           "max |f(z_j)|": fl_(fmax), "max |F(z_j)|": fl_(Fmax), "basis FFT error log2 (f, F)": [lg(db), lg(dd)]}
    def tree_stats(x, acc):
        acc["dL"] = max(acc["dL"], HI(x["dL"])); acc["L"][x["n"]] = max(acc["L"].get(x["n"], 0), HI(x["L"]))
        if x["ch"]:
            for y in x["ch"]: tree_stats(y, acc)
    ts = {"dL": M(0), "L": {}}; tree_stats(nd, ts)
    res["all nodes: max |L10' - L10| log2"] = lg(ts["dL"]); res["max |L10| by node size"] = {str(k): float(v) for k, v in sorted(ts["L"].items())}
    out = {}
    for mode in ("pinned", "reduced"):
        if mode == "pinned":
            cn = iv.sqrt(N) * (Q - 1); Ec = rho[N] * cn + ETA; rnd = S5 * U + U * (1 + S5 * U)
            T0 = cn * Fmax / Q; T1 = cn * fmax / Q
            E0 = (Ec * (Fmax + dd) + cn * dd + rnd * (cn + Ec) * (Fmax + dd)) / Q + ETA
            E1 = (Ec * (fmax + db) + cn * db + rnd * (cn + Ec) * (fmax + db)) / Q + ETA
        else:
            un = iv.sqrt(N) * Q / 2; T0 = T1 = un / Q; E0 = E1 = (rho[N] * un + U * (1 + rho[N]) * un) / Q + ETA
        st = {"leaf": M(0), "mu": M(0), "maxabs": M(0), "terms": {}}
        bound(nd, T0, T1, E0, E1, groot * iv.sqrt(E0 ** 2 + E1 ** 2), c, rho, st)
        top = sorted(st["terms"].items(), key=lambda kv: -kv[1])[:6]
        ok = bool(st["leaf"] <= TOL and st["mu"] < M(2) ** 52 and st["maxabs"] < M(2) ** 52 and st["leaf"] <= M(2) ** -20)
        out[mode] = {"||t0||, ||t1|| bound log2": [lg(T0), lg(T1)], "target error bound log2 (t0, t1)": [lg(E0), lg(E1)],
                     "centre error bound log2": lg(st["leaf"]), "bound / 2^-23": float(st["leaf"] / TOL) * (1 + 2.0 ** -50), "bound (upper endpoint, hex of binary64 rounded up)": math.nextafter(float(st["leaf"]), 1.0).hex(),
                     "|mu'| bound log2": lg(st["mu"]), "largest intermediate norm log2": lg(st["maxabs"]),
                     "largest single terms (node size, operation, log2)": [[k[0], k[1], lg(v)] for k, v in top], "C3": ok}
    res.update(out); res["seconds"] = time.time() - t_
    return res

if __name__ == "__main__":
    print(json.dumps([certify(int(s)) for s in _a[1:]], indent=1))
