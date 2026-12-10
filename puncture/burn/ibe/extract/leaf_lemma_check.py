#!/usr/bin/env python3
"""Numerical check, at 200 bits on saved keys, of the arithmetic-harmonic leaf lemma for the pinned ffLDL tree:
 root pivots are w_j = |f(z_j)|^2 + |g(z_j)|^2 and q^2 / w_j; at every node the two child pivot arrays are the
 pairwise arithmetic and harmonic means of the parent's pivot array (pairs (2i, 2i+1) of the pinned split_fft);
 every leaf lies between the harmonic and arithmetic mean of its root array; the two quantities tested by
 ntrugen.gs_norm are AM(w) and AM(q^2/w). Also: error of the binary64 gs_norm and of the binary64 leaves.
usage: FALCON_PY=... SIGMA_MODE=falcon python3 leaf_lemma_check.py seed..."""
import sys, json
_a = sys.argv; sys.argv = sys.argv[:1]
import mpmath as mp
import ref_compare as rc
from ref_compare import *
import ntrugen
mp.mp.prec = 200
def run(seed):
    key = rc.getkey(seed); f, g, F, G = key[:4]; R = rc.mkroots()
    ff, gf = rc.rfft(f, R), rc.rfft(g, R)
    w = [abs(ff[i])**2 + abs(gf[i])**2 for i in range(N)]; w2 = [mp.mpf(Q)**2 / x for x in w]
    AM = lambda X: sum(X) / len(X); HM = lambda X: len(X) / sum(1 / x for x in X)
    res = {"seed": seed}
    res["AM(w)_vs_exact_integer_sqnorm_relerr_log2"] = rc.lg(abs(AM(w) / (sum(x*x for x in f) + sum(x*x for x in g)) - 1) + mp.mpf(2)**-199)
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]; Bf = [[rc.rfft(p, R) for p in row] for row in B]
    Gm = [[[sum(Bf[i][k][x] * mp.conj(Bf[j][k][x]) for k in (0, 1)) for x in range(N)] for j in (0, 1)] for i in (0, 1)]
    st = {"root": 0, "child": 0, "imag": 0, "pair_eq": 0}; leaves = [[], []]
    def node(Gm, expect, side):
        n = len(Gm[0][0]); D00 = Gm[0][0]; L10 = [Gm[1][0][i] / D00[i] for i in range(n)]
        D11 = [Gm[1][1][i] - L10[i] * mp.conj(L10[i]) * D00[i] for i in range(n)]
        st["imag"] = max(st["imag"], max(abs(x.imag) for x in D00 + D11))
        for X, E in zip((D00, D11), expect):
            st["child" if side is not None else "root"] = max(st["child" if side is not None else "root"], max(abs(X[i].real / E[i] - 1) for i in range(n)))
        if n > 2:
            for X, sd in ((D00, 0), (D11, 1)):
                X = [x.real for x in X]; a, b = rc.rsplit([mp.mpc(x) for x in X], R)
                am = [(X[2*i] + X[2*i+1]) / 2 for i in range(n // 2)]; hm = [2 * X[2*i] * X[2*i+1] / (X[2*i] + X[2*i+1]) for i in range(n // 2)]
                node([[a, b], [[mp.conj(x) for x in b], a]], (am, hm), sd if side is None else side)
        else:
            st["pair_eq"] = max(st["pair_eq"], abs(D00[0] - D00[1]), abs(D11[0] - D11[1]))
            leaves[side] += [D00[0].real, D11[0].real]
    node(Gm, (w, w2), None)
    res["root_pivots_vs_w_and_q2/w_relerr_log2"] = rc.lg(st["root"] + mp.mpf(2)**-199)
    res["child_pivots_vs_pairwise_AM_HM_relerr_log2"] = rc.lg(st["child"] + mp.mpf(2)**-199)
    res["pivot_imag_abs_max"] = float(st["imag"]); res["size2_pair_difference_abs_max"] = float(st["pair_eq"])
    for sd, X, nm in ((0, w, "w"), (1, w2, "q2/w")):
        res[f"leaves_under_{nm}"] = len(leaves[sd])
        res[f"min_leaf/HM({nm})"] = float(min(leaves[sd]) / HM(X)); res[f"max_leaf/AM({nm})"] = float(max(leaves[sd]) / AM(X))
        res[f"AM({nm})/(1.17^2 q)"] = float(AM(X) / (mp.mpf("1.17")**2 * Q)); res[f"HM({nm})/(q/1.17^2)"] = float(HM(X) * mp.mpf("1.17")**2 / Q)
    res["lemma_holds_on_this_key"] = all(res[f"min_leaf/HM({n})"] >= 1 - 1e-40 and res[f"max_leaf/AM({n})"] <= 1 + 1e-40 for n in ("w", "q2/w"))
    # the implemented test and the binary64 tree
    ntrugen.q = Q; g64 = ntrugen.gs_norm(f, g, Q); ex = max(AM(w), AM(w2))
    res["gs_norm_binary64_relerr_log2"] = rc.lg(abs(mp.mpf(g64) / ex - 1) + mp.mpf(2)**-199)
    res["gs_norm_binary64/(1.17^2 q)"] = float(mp.mpf(g64) / (mp.mpf("1.17")**2 * Q))
    T = ffldl_fft([[fft(e) for e in row] for row in gram(B)]); l64 = []
    def walk(t):
        if len(t) == 3: walk(t[1]); walk(t[2])
        else: l64.append(t[0].real)
    walk(T)
    allref = []
    def order(Gm):                      # same traversal order as the binary64 tree (T0 then T1)
        n = len(Gm[0][0]); D00 = Gm[0][0]; L10 = [Gm[1][0][i] / D00[i] for i in range(n)]
        D11 = [Gm[1][1][i] - L10[i] * mp.conj(L10[i]) * D00[i] for i in range(n)]
        if n > 2:
            for X in (D00, D11):
                a, b = rc.rsplit(X, R); order([[a, b], [[mp.conj(x) for x in b], a]])
        else: allref.extend([D00[0].real, D11[0].real])
    order(Gm)
    res["binary64_leaf_relerr_log2_max"] = rc.lg(max(abs(mp.mpf(a) / b - 1) for a, b in zip(l64, allref)))
    s64 = [eb.SIGMA / math.sqrt(x) for x in l64]
    res["binary64_width_min_minus_sigmin"] = min(s64) - eb.SIGMIN; res["maxsigma_minus_binary64_width_max"] = rc.sz.MAX_SIGMA - max(s64)
    return res
out = [run(int(s)) for s in _a[1:]]
out.append({"exact_width_interval_from_lemma": [float(mp.mpf(eb.SIGMA) / (mp.mpf("1.17") * mp.sqrt(Q))), float(mp.mpf(eb.SIGMA) * mp.mpf("1.17") / mp.sqrt(Q))],
            "sigma64/(1.17 sqrt q) - sigmin": float(mp.mpf(eb.SIGMA) / (mp.mpf("1.17") * mp.sqrt(Q)) - mp.mpf(eb.SIGMIN))})
print(json.dumps(out, indent=1))
