# Independent re-derivation checker (reviewer's own code; 400-bit mpmath, not interval).
# Only ref_compare.getkey/gram and the pinned falcon.py functions are imported (they are the objects under study).
import sys, os, json, math, random
ext = '/home/ubuntu/repos/pqc-research-archive/puncture/burn/ibe/extract'
sys.path.insert(0, ext); _a = sys.argv; sys.argv = sys.argv[:1]
import mpmath as mp
import ref_compare as rc
from ref_compare import N, Q, fft, gram, ffldl_fft
from fft import split_fft, merge_fft
from fft_constants import roots_dict
mp.mp.prec = 400
u = mp.mpf(2) ** -53
seed = int(_a[1]); S5 = {"sqrt5": mp.sqrt(5), "1+sqrt2": 1 + mp.sqrt(2)}
# exact roots, paired with the table by nearest primitive root (brute force over neighbours)
R = {}; eps = {}
for n, ws in roots_dict.items():
    out = []; e = mp.mpf(0)
    for w in ws:
        k0 = int(mp.nint(mp.atan2(mp.mpf(w.imag), mp.mpf(w.real)) * n / mp.pi))
        d, k = min((abs(mp.mpc(w.real, w.imag) - mp.expjpi(mp.mpf(k) / n)), k) for k in range(k0 - 2, k0 + 3))
        out.append(mp.expjpi(mp.mpf(k) / n)); e = max(e, d)
    R[n] = out; eps[n] = e
eps[2] = mp.mpf(0)
def xfft(f):
    n = len(f)
    if n == 2: return [mp.mpc(f[0], f[1]), mp.mpc(f[0], -f[1])]
    a, b = xfft(f[0::2]), xfft(f[1::2]); w = R[n]; o = [None] * n
    for i in range(n // 2): x = w[2*i] * b[i]; o[2*i] = a[i] + x; o[2*i+1] = a[i] - x
    return o
def xsplit(x):
    n = len(x); w = R[n]
    return [(x[2*i] + x[2*i+1]) / 2 for i in range(n // 2)], [(x[2*i] - x[2*i+1]) / 2 * mp.conj(w[2*i]) for i in range(n // 2)]
def xmerge(a, b):
    n = 2 * len(a); w = R[n]; o = [None] * n
    for i in range(n // 2): x = w[2*i] * b[i]; o[2*i] = a[i] + x; o[2*i+1] = a[i] - x
    return o
def nrm(x): return mp.sqrt(sum(abs(v) ** 2 for v in x) / len(x))
key = rc.getkey(seed); f, g, F, G = [list(map(int, p)) for p in key[:4]]
ff, gf, Ff, Gf = [xfft(p) for p in (f, g, F, G)]
G00 = [abs(gf[i])**2 + abs(ff[i])**2 for i in range(N)]
G10 = [Gf[i] * mp.conj(gf[i]) + Ff[i] * mp.conj(ff[i]) for i in range(N)]
G11 = [abs(Gf[i])**2 + abs(Ff[i])**2 for i in range(N)]
B = [[g, [-x for x in f]], [G, [-x for x in F]]]
T64 = ffldl_fft([[fft(e) for e in row] for row in gram(B)])
def tree(d00, g10, g11, T):
    n = len(d00); l = [g10[i] / d00[i] for i in range(n)]; D11 = [g11[i] - abs(g10[i])**2 / d00[i] for i in range(n)]
    nd = {"n": n, "l": l, "L": max(abs(x) for x in l), "Lp": max(abs(mp.mpc(z.real, z.imag)) for z in T[0]),
          "dL": max(abs(mp.mpc(T[0][i].real, T[0][i].imag) - l[i]) for i in range(n)), "minD11": min(D11), "lam": [max(d00), max(D11)],
          "imag": 0}
    if n > 2:
        nd["ch"] = []; nd["leaves"] = []
        for X, sub in ((d00, T[1]), (D11, T[2])):
            a, b = xsplit(X); nd["imag"] = max(nd["imag"], max(abs(mp.im(x)) for x in a)); a = [mp.re(x) for x in a]
            c = tree(a, [mp.conj(x) for x in b], a, sub); nd["ch"].append(c); nd["leaves"].append(c["leaves"][0] + c["leaves"][1])
            # eigenvalue fact (b)2: child Gram eigenvalues at slot i are X_2i, X_2i+1
            assert max(abs(max(a[i] + abs(b[i]), a[i] - abs(b[i])) - max(X[2*i], X[2*i+1])) for i in range(n // 2)) < mp.mpf(2) ** -300 * max(X)
    else:
        assert abs(d00[0] - d00[1]) < mp.mpf(2)**-300 * d00[0] and abs(D11[0] - D11[1]) < mp.mpf(2)**-300 * D11[0]
        nd["ch"] = None; nd["leaves"] = [[d00[0]], [D11[0]]]
    return nd
nd = tree(G00, G10, G11, T64)
RHO = 19 + mp.mpf(2) ** -20
def consts(s5):
    c = {n: ((1 + u) * (1 + eps[n]) * (1 + s5 * u) - 1 if n > 2 else u) for n in eps}   # exact product form, no slack factor
    rho = {2: mp.mpf(0)}; n = 4
    while n <= N: rho[n] = (1 + rho[n // 2]) * (1 + c[n]) - 1; n *= 2
    return c, rho
def bound(nd, T0, T1, E0, E1, acc, c, rho, s5, st):
    # reviewer's derivation (report section 4); every line is a bound proved there
    n = nd["n"]; last = nd["ch"] is None
    R1 = RHO * mp.sqrt(2 * sum(nd["leaves"][1]) / nd["minD11"])
    g = [1, 1] if last else [mp.sqrt(nd["lam"][k] / min(nd["leaves"][k])) for k in (0, 1)]
    s1 = c[n] * (T1 + E1)                                  # split rounding of t1'
    in1 = E1 + s1                                           # total input error of child 1 (pair norm)
    acc1 = min(acc + g[1] * s1, g[1] * in1)
    ez = rho[n] * (T1 + R1)                                 # z1' - z1
    m = R1 + E1 + ez                                        # ||t1' - z1'||
    a = u * m; b = s5 * u * nd["Lp"] * (m + a)              # sub rounding, product rounding
    P = nd["dL"] * R1 + nd["Lp"] * (E1 + ez + a) + b        # ||p' - (t1 - z1) l||
    T0b = T0 + nd["L"] * R1
    s = u * (T0b + E0 + P)                                  # add rounding
    om = nd["dL"] * (R1 + E1) + nd["Lp"] * (ez + a) + b + s
    E0b = E0 + P + s
    s0 = c[n] * (T0b + E0b)
    acc0 = min(acc + g[0] * (om + s0), g[0] * (E0b + s0))
    st["terms"][n] = max(st["terms"].get(n, 0), g[0] * nd["dL"] * (R1 + E1))
    if last:
        st["leaf"] = max(st["leaf"], acc1, acc0); st["mu"] = max(st["mu"], T1 + acc1, T0b + acc0); return
    bound(nd["ch"][1], T1, T1, in1, in1, acc1, c, rho, s5, st)
    bound(nd["ch"][0], T0b, T0b, E0b + s0, E0b + s0, acc0, c, rho, s5, st)
res = {"seed": seed, "eps_max/u": float(max(eps.values()) / u), "root L": float(nd["L"]), "root dL log2": float(mp.log(nd["dL"], 2))}
groot = mp.sqrt(max(G00[i] + G11[i] for i in range(N)) / min(nd["leaves"][0] + nd["leaves"][1])); res["groot"] = float(groot)
for name, s5 in S5.items():
    c, rho = consts(s5); un = mp.sqrt(N) * Q / 2; T = un / Q; E = (rho[N] + u * (1 + rho[N])) * un / Q
    st = {"leaf": mp.mpf(0), "mu": mp.mpf(0), "terms": {}}
    bound(nd, T, T, E, E, groot * mp.sqrt(2) * E, c, rho, s5, st)
    res[name] = {"c(N)/u": float(c[N] / u), "rho(N)/u": float(rho[N] / u), "centre bound log2": float(mp.log(st["leaf"], 2)),
                 "bound/2^-23": float(st["leaf"] * 2 ** 23), "mu bound log2": float(mp.log(st["mu"], 2)),
                 "largest dL*residual term (size, log2)": max(((float(mp.log(v, 2)), k) for k, v in st["terms"].items()))[::-1]}
# ---- numerical validation of the exact facts on this key (sanity; identities are proved in the report) ----
random.seed(seed)
def xrec(t, nd_, zs, log):
    n = len(t[0])
    if n > 1:
        z1 = xmerge(*xrec(xsplit(t[1]), nd_["ch"][1] if nd_["ch"] else None, zs, log)) if n > 2 else xmerge(*xleaf(xsplit(t[1]), nd_["leaves"][1][0], zs, log))
        t0b = [t[0][i] + (t[1][i] - z1[i]) * nd_["l"][i] for i in range(n)]
        z0 = xmerge(*xrec(xsplit(t0b), nd_["ch"][0], zs, log)) if n > 2 else xmerge(*xleaf(xsplit(t0b), nd_["leaves"][0][0], zs, log))
        return [z0, z1]
def xleaf(t, d, zs, log):
    out = []
    for k in (0, 1):
        mu = t[k][0]; z = next(zs) if zs is not None else None
        if z is None: z = int(mp.nint(mp.re(mu))) + random.randint(-19, 19)
        log.append((mu, z, d)); out.append([mp.mpf(z)])
    return out
t = [xfft([mp.mpf(random.randint(-Q // 2, Q // 2)) / Q for _ in range(N)]) for _ in range(2)]
log = []; z = xrec(t, nd, None, log)
r = [[t[k][i] - z[k][i] for i in range(N)] for k in (0, 1)]
lhs = sum(G00[i] * abs(r[0][i])**2 + G11[i] * abs(r[1][i])**2 + 2 * mp.re(r[1][i] * G10[i] * mp.conj(r[0][i])) for i in range(N)) / N
rhs = sum(d * (mp.re(mu) - zz) ** 2 for mu, zz, d in log)
res["residual identity rel. defect"] = float(abs(lhs - rhs) / rhs); res["max |Im centre| exact"] = float(max(abs(mp.im(mu)) for mu, _, _ in log))
# residual of second half at the root against the bound with rho_max = 19 (offsets drawn within 19 of round(mu))
rmax = max(abs(mp.re(mu) - zz) for mu, zz, _ in log)
res["root ||t1-z1|| / bound"] = float(nrm(r[1]) / (rmax * mp.sqrt(2 * sum(nd["leaves"][1]) / nd["minD11"])))
# gain: perturb the input by a random COMPLEX vector (not the FFT of a real polynomial), same integers
e = [[mp.mpc(random.gauss(0, 1), random.gauss(0, 1)) for _ in range(N)] for _ in range(2)]
t2 = [[t[k][i] + e[k][i] for i in range(N)] for k in (0, 1)]; log2 = []; xrec(t2, nd, iter([zz for _, zz, _ in log]), log2)
en = mp.sqrt(nrm(e[0])**2 + nrm(e[1])**2); lamroot = max((G00[i] + G11[i] + mp.sqrt((G00[i] - G11[i])**2 + 4 * abs(G10[i])**2)) / 2 for i in range(N))
res["gain: max over leaves |d mu| / (||e|| sqrt(lam/d_l))"] = float(max(abs(log2[i][0] - log[i][0]) / (en * mp.sqrt(lamroot / log[i][2])) for i in range(len(log))))
q2 = sum(log[i][2] * abs(log2[i][0] - log[i][0])**2 for i in range(len(log)))
eGe = sum(G00[i] * abs(e[0][i])**2 + G11[i] * abs(e[1][i])**2 + 2 * mp.re(e[1][i] * G10[i] * mp.conj(e[0][i])) for i in range(N)) / N
res["gain identity rel. defect (complex e)"] = float(abs(q2 - eGe) / eGe)
# ---- per-operation sanity: binary64 split/merge against exact, in units of c(n)*norm (must be <= 1) ----
c, rho = consts(mp.sqrt(5)); worst = {"split": 0.0, "merge": 0.0, "fft": 0.0}
for n in (4, 8, 64, 256, 1024):
    for _ in range(3):
        x = [complex(random.gauss(0, 1), random.gauss(0, 1)) * 2.0 ** random.randint(-8, 8) for _ in range(n)]; X = [mp.mpc(v.real, v.imag) for v in x]
        a, b = split_fft(x); A, Bx = xsplit(X)
        err = mp.sqrt(nrm([mp.mpc(a[i].real, a[i].imag) - A[i] for i in range(n // 2)])**2 + nrm([mp.mpc(b[i].real, b[i].imag) - Bx[i] for i in range(n // 2)])**2)
        worst["split"] = max(worst["split"], float(err / (c[n] * nrm(X))))
        m = merge_fft([x[:n // 2], x[n // 2:]]); Mx = xmerge(X[:n // 2], X[n // 2:])
        worst["merge"] = max(worst["merge"], float(nrm([mp.mpc(m[i].real, m[i].imag) - Mx[i] for i in range(n)]) / (c[n] * mp.sqrt(nrm(X[:n // 2])**2 + nrm(X[n // 2:])**2))))
for _ in range(3):
    p = [random.randint(-Q // 2, Q // 2) for _ in range(N)]; a = fft(p); A = xfft(p)
    worst["fft"] = max(worst["fft"], float(nrm([mp.mpc(a[i].real, a[i].imag) - A[i] for i in range(N)]) / (rho[N] * mp.sqrt(sum(v * v for v in p)))))
res["observed error / bound (split c(n), merge c(n), fft rho(N))"] = worst
print(json.dumps(res, indent=1))
