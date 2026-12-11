#!/usr/bin/env python3
"""Part 1, refinement of p1_bounds.py (same derivation; less lossy handling of the a = r h dependence).
Three treatments of eps = e1 + delta_u(r h + e1), all conditional on r:
  'wc'    rigorous for every h: coordinates independent given r, class of each coordinate arbitrary.
          rep=1: classes reduced to two by stochastic domination, then EXACT maximum over the number n of
          coordinates in class 1.  rep=4: min( sup-survival domination per 4-cycle , Chernoff on Q with sup mgf ).
  'unif'  NOT a bound: a_i i.i.d. uniform on Z_q (heuristic comparison only).
Tail of <b,g>: 'chernoff' (sub-Gaussian mgf) and 'sharp' ((1+delta) Q((T-shift)/s), local-limit bound)."""
import numpy as np, json, sys, itertools, time, collections
from math import log, log2, sqrt
from p1_bounds import (Q, N, SIGMA, LNR1, ALPHA, chi_pmf, delta_table, comp, sup_survival_to_pmf, conv_pow,
                       tails, ROWS, L0, DL, UNDERFLOW_SLACK, l2)

def class_table(chi, du, mode):
    sup = sorted(chi); dl = delta_table(du, mode).astype(np.int64); a = np.arange(Q, dtype=np.int64)
    cols = [e + dl[(a + e) % Q] for e in sup]; B = max(int(np.abs(c).max()) for c in cols)
    key = np.zeros(Q, dtype=np.int64)
    for c in cols: key = key * (2 * B + 1) + (c + B)
    _, idx, cnt = np.unique(key, return_index=True, return_counts=True)
    return [tuple(int(c[i]) for c in cols) for i in idx], cnt / Q, B

def surv(p): return np.concatenate([np.cumsum(p[::-1])[::-1], [0.0]])
def dominated(p, q): return bool(np.all(surv(p) <= surv(q) + 1e-15))
def supmerge(p, q): return sup_survival_to_pmf([p, q], len(p))

def reduce_to_two(pm):
    uniq = []
    for p in pm:
        if not any(np.allclose(p, u) for u in uniq): uniq.append(p)
    nd = [p for i, p in enumerate(uniq) if not any(j != i and dominated(p, u) for j, u in enumerate(uniq))]
    mean = lambda p: float((p * np.arange(len(p))).sum())
    while len(nd) > 2:
        best = None
        for i in range(len(nd)):
            for j in range(i + 1, len(nd)):
                m = supmerge(nd[i], nd[j]); cost = mean(m) - max(mean(nd[i]), mean(nd[j]))
                if best is None or cost < best[0]: best = (cost, i, j, m)
        _, i, j, m = best
        nd = [p for k, p in enumerate(nd) if k not in (i, j)] + [m]
        nd = [p for i, p in enumerate(nd) if not any(j != i and dominated(p, u) for j, u in enumerate(nd))]
    return nd

def fK(t, K): return np.minimum(1.0, t) ** K

def rep1(name, chiname, du, dv, mode, K=4):
    chi = chi_pmf(chiname); Bchi = max(chi); sup = sorted(chi); pe = np.array([chi[e] for e in sup])
    dvmax = int(np.abs(delta_table(dv, "nearest")).max())
    classes, freq, Beps = class_table(chi, du, mode)
    T = Q // 4 - Bchi - dvmax; shift = max(Bchi, Beps)
    pr2 = np.zeros(Bchi ** 2 + 1)
    for e, p in chi.items(): pr2[e * e] += p
    pm = []
    for c in classes:
        p = np.zeros(Beps ** 2 + 1)
        for eps, w in zip(c, pe): p[eps * eps] += w
        pm.append(p)
    Wr = conv_pow(pr2, N)
    wmax = N * (Bchi ** 2 + Beps ** 2); wv = np.arange(wmax + 1, dtype=np.float64)
    ch, sh = tails(T, shift, wv, L0, DL)
    fs = {("chernoff", 1): fK(512 * ch, 1), ("chernoff", K): fK(512 * ch, K), ("sharp", 1): fK(512 * sh, 1), ("sharp", K): fK(512 * sh, K)}
    # g(x) = E f(x + W_r)
    gs = {k: np.correlate(f, Wr, mode="valid") for k, f in fs.items()}    # g[x] = sum_w Wr[w] f[x+w], x = 0..N*Beps^2
    res = {}
    # heuristic uniform-a
    mix = sum(f_ * p for f_, p in zip(freq, pm)); Wm = conv_pow(mix, N)
    res["unif"] = {k: float((Wm * g[:len(Wm)]).sum()) for k, g in gs.items()}
    two = reduce_to_two(pm)
    if len(two) == 1:
        We = conv_pow(two[0], N); res["wc"] = {k: float((We * g[:len(We)]).sum()) + UNDERFLOW_SLACK for k, g in gs.items()}
        res["wc_argmax_n"] = None
    else:
        P1, P2 = two
        pow2 = [np.array([1.0])]
        for _ in range(N): pow2.append(np.convolve(pow2[-1], P2))
        best = {k: (0.0, -1) for k in gs}; A = np.array([1.0])
        for n in range(N + 1):
            Bm = pow2[N - n]
            for k, g in gs.items():
                # sum_{x,y} A[x] Bm[y] g[x+y]
                h = np.correlate(g[:len(A) + len(Bm) - 1], Bm, mode="valid")   # h[x] = sum_y Bm[y] g[x+y]
                v = float((A * h[:len(A)]).sum())
                if v > best[k][0]: best[k] = (v, n)
            A = np.convolve(A, P1)
        res["wc"] = {k: best[k][0] + UNDERFLOW_SLACK for k in gs}; res["wc_argmax_n"] = {str(k): best[k][1] for k in gs}
        res["wc_classes"] = [p.tolist() for p in two]
    return dict(row=name, T=T, shift=shift, dvmax=dvmax, Beps=Beps), res

def rep4(name, chiname, du, dv, mode, K=4):
    chi = chi_pmf(chiname); Bchi = max(chi); sup = sorted(chi); pe = np.array([chi[e] for e in sup])
    dvmax = int(np.abs(delta_table(dv, "nearest")).max())
    classes, freq, Beps = class_table(chi, du, mode)
    T = Q - 1 - 4 * (Bchi + dvmax); shift = 4 * max(Bchi, Beps)
    def cyc(v, sgn):
        a, b, c, d = v
        return a*a + b*b + c*c + d*d + sgn * (a*b + b*c + c*d - d*a)
    grid = np.array(list(itertools.product(range(len(sup)), repeat=4))); wgt = pe[grid].prod(1)
    carr = np.array(classes); sv = np.array(sup); size_e = 8 * Beps ** 2 + 1
    lam = np.linspace(0.0, 0.25, 126)
    acc = {m: {(t, k): 0.0 for t in ("chernoff", "sharp") for k in (1, K)} for m in ("wc_dom", "wc_chernoffQ", "unif")}
    for sgn in (+1, -1):
        qr = cyc([sv[grid[:, i]] for i in range(4)], sgn); pr = np.bincount(qr, weights=wgt, minlength=int(qr.max()) + 1)
        S = np.zeros(size_e + 1); mix = np.zeros(size_e)
        E = np.exp(np.outer(lam, np.arange(size_e)))                # lam x size
        Msup = np.zeros(len(lam))
        for tup in itertools.product(range(len(classes)), repeat=4):
            qe = cyc([carr[tup[i]][grid[:, i]] for i in range(4)], sgn)
            p = np.bincount(qe, weights=wgt, minlength=size_e)
            S = np.maximum(S, surv(p)); mix += np.prod([freq[t] for t in tup]) * p
            Msup = np.maximum(Msup, E @ p)
        S[0] = 1.0; zstar = S[:-1] - S[1:]
        Qr = conv_pow(pr, N // 4)
        laws = {"wc_dom": np.convolve(Qr, conv_pow(zstar, N // 4)), "unif": np.convolve(Qr, conv_pow(mix, N // 4))}
        qmax = len(laws["wc_dom"]) - 1; qv = np.arange(qmax + 1, dtype=np.float64)
        ch, sh = tails(T, shift, 4 * qv, L0, DL)
        # Chernoff tail of Q = Q_r + Q_eps : P(Q >= x) <= min_lam exp(-lam x + 256 (ln M_r + ln Msup))
        lnM = (N // 4) * (np.log(np.exp(np.outer(lam, np.arange(len(pr)))) @ pr) + np.log(Msup))
        G = np.minimum(1.0, np.exp(np.min(lnM[:, None] - np.outer(lam, qv), axis=0)))
        for t, tl in (("chernoff", ch), ("sharp", sh)):
            for k, mult in ((1, 256 * 8), (K, 256 * 16)):
                f = fK(mult * tl, k)
                for m in ("wc_dom", "unif"): acc[m][(t, k)] += float((laws[m] * f).sum())
                df = np.diff(f, prepend=0.0)                   # f(0) = 0
                acc["wc_chernoffQ"][(t, k)] += float((df * G).sum())
    res = {"unif": acc["unif"], "wc_dom": acc["wc_dom"], "wc_chernoffQ": acc["wc_chernoffQ"],
           "wc": {k: min(acc["wc_dom"][k], acc["wc_chernoffQ"][k]) + UNDERFLOW_SLACK for k in acc["wc_dom"]}}
    return dict(row=name, T=T, shift=shift, dvmax=dvmax, Beps=Beps), res

if __name__ == "__main__":
    out = []
    only = sys.argv[2:] 
    for name, chiname, rep, du, dv, mode in ROWS:
        if only and name not in only: continue
        t = time.time()
        meta, res = (rep1 if rep == 1 else rep4)(name, chiname, du, dv, mode)
        rec = dict(meta); rec["log2"] = {}
        for m, d in res.items():
            if not isinstance(d, dict) or m == "wc_argmax_n": continue
            rec["log2"][m] = {f"{t_}_p{k}": l2(v) for (t_, k), v in d.items()}
        rec["real_log2"] = {f"{t_}_p{k}": ALPHA * (l2(v) + k * LNR1 / log(2)) for (t_, k), v in res["wc"].items()}
        rec["wc_argmax_n"] = res.get("wc_argmax_n")
        out.append(rec)
        w = rec["log2"]["wc"]; u = rec["log2"]["unif"]; r = rec["real_log2"]
        print(f"{name:10s} wc: chern p1 {w['chernoff_p1']:.2f} p4 {w['chernoff_p4']:.2f} | sharp p1 {w['sharp_p1']:.2f} p4 {w['sharp_p4']:.2f}"
              f" | real sharp p1 {r['sharp_p1']:.2f} p4 {r['sharp_p4']:.2f} || unif(heur): chern p1 {u['chernoff_p1']:.2f} sharp p1 {u['sharp_p1']:.2f} p4 {u['sharp_p4']:.2f}"
              f"  argmax_n={rec['wc_argmax_n']} [{time.time()-t:.0f}s]", flush=True)
        if "wc_dom" in rec["log2"]: print("   C detail:", rec["log2"]["wc_dom"], rec["log2"]["wc_chernoffQ"], flush=True)
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "p1_bounds2.json", "w"), indent=1)
