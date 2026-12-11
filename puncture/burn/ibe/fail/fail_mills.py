#!/usr/bin/env python3
"""IBE_BURN.md section 4c: (1) the bounds of 4b sharpened by a Gaussian tail (Mills) in place of Chernoff, through a
discrete-to-continuous comparison; (2) the candidate "variance 1, du = 22, lower-endpoint Decompress" (Astra 6.3).
Derived independently of that review's files, which were not available here.

Comparison lemma.  s ~ D_{Z,sigma}^n, a in Z^n, T > 0.  For k in Z^n and C = [-1/2,1/2]^n, Jensen gives
int_C rho(k+u) du >= rho(k) exp(-n / (24 sigma^2)); and rho(Z) >= sigma sqrt(2 pi) (Poisson).  Hence
P(a.s > T) <= exp(n/(24 sigma^2)) P(a.Y > T - |a|_1/2), Y ~ N(0, sigma^2 I), and with Q(x) <= phi(x)/x:
P(a.s > T) <= e^{n/(24 sigma^2)} * sigma |a|_2 / (T' sqrt(2 pi)) * exp(-T'^2 / (2 sigma^2 |a|_2^2)),  T' = T - |a|_1/2.
Then exp(-T'^2/(2 sigma^2 V)) <= exp(-lam T' + lam^2 sigma^2 V / 2) and sqrt(V) e^{aV} <= e^{(a+b)V} / sqrt(2 e b)
(or sqrt(V) <= sqrt(Vmax)); the expectation of e^{a'V} is bounded exactly as in 4b (worst residue of r h per coordinate).
"""
import json, itertools
from math import sqrt, log, log2, exp, pi, e as E_
import numpy as np, fail_bound as fb
Q, N, SIGMA, chi, best, transfer = fb.Q, fb.N, fb.SIGMA, fb.chi, fb.best, fb.transfer
SIG = SIGMA * (1 + 1e-12); JEN = 2 * N / (24 * SIGMA ** 2); B1 = fb.B1; y_all = np.arange(Q, dtype=np.int64)

def dlow(j, d): return (-((-(2 * j.astype(np.int64) - 1) * Q) >> (d + 1))) % Q          # ceil((2j-1) q / 2^(d+1)) mod q
def delta(d, rule):
    c = fb.comp(y_all, d); u = fb.decomp(c, d) % Q if rule == "nearest" else dlow(c, d)
    if rule == "low":                                        # exhaustive: D_low(j) is the circularly least element of bin j
        assert (fb.comp(u, d) == c).all() and (fb.comp((u - 1) % Q, d) != c).all() and int(((y_all - u) % Q).max()) < (Q >> d) + 1
    z = (u - y_all) % Q; return np.where(z > Q // 2, z - Q, z), c

def patterns(c, dl):
    vals = sorted(c); pat = np.stack([e + dl[(y_all + e) % Q] for e in vals], 1); pats, cnt = np.unique(pat, axis=0, return_counts=True)
    return vals, pats, cnt

def binmass(c, comp_):
    """max over t in Z_q and over symbols j of P_e(Compress(t + e) = j): the per-coordinate collision term of section 2a/3.2"""
    vals = sorted(c); sym = np.stack([comp_[(y_all + e) % Q] for e in vals], 1); best_ = 0.0
    for i in range(len(vals)):
        m = np.zeros(Q)
        for k in range(len(vals)): m += c[vals[k]] * (sym[:, k] == sym[:, i])
        best_ = max(best_, float(m.max()))
    return best_

def rep1(tag, name, du, dv, rule):
    c = chi(name); emax = max(c); Dv = int(np.abs(fb.cdelta(dv)).max()); T = B1 - emax - Dv; out = {"row": tag, "chi": name, "du": du, "dv": dv, "Decompress(u)": rule, "T": T}
    if du >= 23: pats = np.array([sorted(c)]); vals = sorted(c); cnt = np.array([Q]); out["collision term per coordinate"] = max(c.values())
    else:
        dl, cm = delta(du, rule); vals, pats, cnt = patterns(c, dl); out["collision term per coordinate"] = binmass(c, cm)
    pr = np.array([c[e] for e in vals]); wmax = int(np.abs(pats).max()); m2 = (pats.astype(float) ** 2 * pr).sum(1)
    out["patterns"] = int(len(pats)); out["max |e + delta_u|"] = wmax; out["second moment of e + delta_u: worst / mean over residues"] = [float(m2.max()), float((m2 * cnt).sum() / Q)]
    Tp = T - N * (emax + wmax) / 2; Vmax = N * (emax ** 2 + wmax ** 2)
    def mg(a, k=1): return N * (log(float((pr * np.exp(a * np.array(vals, float) ** 2)).sum())) + log(float((np.exp(a * pats.astype(float) ** 2) * pr).sum(1).max())))
    def chern(lam, k): return (k * log(512) - k * lam * T + mg(k * (SIG * lam) ** 2 / 2)) / log(2)
    def mills(lam, k, b):
        pre = k * (log(512) + JEN + log(SIG / (Tp * sqrt(2 * pi)))); a = k * (SIG * lam) ** 2 / 2
        if b is None: return (pre + k / 2 * log(Vmax) - k * lam * Tp + mg(a)) / log(2)
        return (pre - k / 2 * log(2 * E_ * b / k) - k * lam * Tp + mg(a + b)) / log(2)        # V^{k/2} e^{-bV} <= (k/(2 e b))^{k/2}
    for k in (1, 4):
        lam, v = best(lambda l: chern(l, k), 1e-6, 2e-4 / k, it=50); r = {"Chernoff (4b)": [v, transfer(v, k)]}
        lam, v1 = best(lambda l: mills(l, k, None), 1e-6, 2e-4 / k, it=50); v2 = min(best(lambda l: mills(l, k, b), 1e-6, 2e-4 / k, it=50)[1] for b in np.geomspace(1e-6, 1e-2, 60))
        v = min(v1, v2); r["Gaussian tail: sqrt(Vmax) / exp trick"] = [v1, v2]; r["Gaussian tail"] = [v, transfer(v, k)]; out["k=%d (log2 forward, log2 E-1/C-1)" % k] = r
    return out

def rep4(tag, name, du, dv, rule):
    c = chi(name); emax = max(c); Dv = int(np.abs(fb.cdelta(dv)).max()); T = Q - 1 - 4 * (emax + Dv); dl, cm = delta(du, rule); vals, pats, cnt = patterns(c, dl)
    pr = np.array([c[e] for e in vals]); L = int(np.abs(pats).max()); out = {"row": tag, "chi": name, "du": du, "dv": dv, "Decompress(u)": rule, "T4": T, "patterns": int(len(pats)), "max |e + delta_u|": L,
           "collision term per coordinate": binmass(c, cm)}
    def law(p):
        v = np.zeros(2 * L + 1)
        for x, w in zip(p, pr): v[x + L] += w
        return v
    PI = np.stack([law(p) for p in pats]); PIr = law(np.array(vals)); eps = [(1,) + s for s in itertools.product((1, -1), repeat=3)]; g = np.meshgrid(*[np.arange(-L, L + 1)] * 4, indexing="ij")
    def quad(e):
        tot = 0
        for i in range(4):
            s = 0
            for j in range(4): s = s + e[j] * (-1 if i - j < 0 else 1) * g[(i - j) % 4]
            tot = tot + s * s
        return tot.astype(np.float64)
    qd = [quad(e) for e in eps]; Tp = T - 4 * N * (emax + L) / 2; Vmax = 16 * N * (emax ** 2 + L ** 2)          # |E a|_1 <= 4 |a|_1, |E a|_2^2 <= 16 |a|_2^2
    def mg(a):
        w = -1e300
        for q_ in qd:
            K = np.exp(a * q_); mr = float(np.einsum("abcd,a,b,c,d->", K, PIr, PIr, PIr, PIr)); me = float(np.einsum("abcd,pa,qb,rc,sd->pqrs", K, PI, PI, PI, PI, optimize=True).max()); w = max(w, log(mr) + log(me))
        return (N // 4) * w
    def chern(lam): return (log(256 * 16) - lam * T + mg((SIG * lam) ** 2 / 2)) / log(2)
    def mills(lam, b):
        pre = log(256 * 16) + JEN + log(SIG / (Tp * sqrt(2 * pi))); a = (SIG * lam) ** 2 / 2
        if b is None: return (pre + .5 * log(Vmax) - lam * Tp + mg(a)) / log(2)
        return (pre - .5 * log(2 * E_ * b) - lam * Tp + mg(a + b)) / log(2)
    lam, v = best(chern, 1e-7, 6e-5, it=25); r = {"Chernoff (4b)": [v, transfer(v, 1)]}
    v1 = best(lambda l: mills(l, None), 1e-7, 6e-5, it=25)[1]; v2 = min(best(lambda l: mills(l, b), 1e-7, 6e-5, it=20)[1] for b in np.geomspace(3e-6, 3e-4, 8))
    v = min(v1, v2); r["Gaussian tail: sqrt(Vmax) / exp trick"] = [v1, v2]; r["Gaussian tail"] = [v, transfer(v, 1)]; out["k=1 (log2 forward, log2 E-1/C-1)"] = r
    return out

if __name__ == "__main__":
    res = {"sigma used": SIG, "jensen factor ln": JEN}
    import os, sys
    # Every row is recomputed unless --resume is given.  (At tag ibe-burn-review-r3 rows present in fail_mills.json
    # were skipped silently, so a rerun next to the archived JSON reproduced nothing.)
    if "--resume" in sys.argv and os.path.exists("fail_mills.json"):
        res.update(json.load(open("fail_mills.json"))); print("--resume: keeping rows", [k for k in res if isinstance(res[k], dict)], flush=True)
    rows1 = (("A", "cbd2", 23, 4, "nearest"), ("B", "tern", 22, 4, "nearest"), ("B-low", "tern", 22, 4, "low"), ("D-nearest", "cbd2", 22, 4, "nearest"), ("D", "cbd2", 22, 4, "low"),
             ("E", "cbd2", 23, 3, "nearest"), ("F", "tern", 22, 3, "low"), ("F-nearest", "tern", 22, 3, "nearest"), ("G", "cbd2", 22, 3, "low"))
    for args in rows1:
        if args[0] in res: continue
        res[args[0]] = rep1(*args); print(json.dumps(res[args[0]], indent=1), flush=True); json.dump(res, open("fail_mills.json", "w"), indent=1)
    for args in (("C", "cbd4", 21, 3, "nearest"), ("C-low", "cbd4", 21, 3, "low")):
        if args[0] in res: continue
        res[args[0]] = rep4(*args); print(json.dumps(res[args[0]], indent=1), flush=True); json.dump(res, open("fail_mills.json", "w"), indent=1)
