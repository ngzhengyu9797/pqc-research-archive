#!/usr/bin/env python3
"""Binary64 extraction against a high-precision reference, call by call (evidence about tested executions only).

For each master key (generated from a recorded seed) and each identity:
  1. run the pinned binary64 sampler (falcon.py 5145a81, ffsampling_fft and samplerz unmodified) and record,
     at every samplerz call, the centre and width it was given and the integer it returned;
  2. rebuild FFT roots, basis FFT, Gram matrix, LDL tree and target at PREC bits from the exact integer basis
     and the exact target point * (G, -F) / q, and run the same recursion with the recorded integers replayed,
     so every reference centre is conditioned on the same earlier choices;
  3. per call: |centre64 - centre_ref|, |sigma64 - sigma_ref| / sigma_ref, sigma_ref - sigmin, MAX_SIGMA - sigma_ref;
  4. final step: binary64 pre-rounding values of z B against the reference, their distance from a rounding
     boundary, and equality of the rounded preimage with the exact integer z B.
usage: FALCON_PY=... SIGMA_MODE=falcon python3 ref_compare.py seed n_ids [prec] [out.json]
       ... python3 ref_compare.py --replay trace.json prec     (re-evaluate a saved worst trace at another precision)
"""
import sys, os, json, pickle, cmath, math
_argv = sys.argv; sys.argv = sys.argv[:1]
import numpy as np
import mpmath as mp
import extract_bench as eb
from extract_bench import N, Q, fft, ifft, add_fft, mul_fft, gram, ffldl_fft, ffsampling_fft, normalize_tree, hid, negmul, polyinv, keygen
import ffsampling as ffs, samplerz as sz
from fft_constants import roots_dict
from fft import split_fft

KEYDIR = os.environ.get("KEYDIR", os.path.expanduser("~/ibe_keys"))

def getkey(seed):
    p = os.path.join(KEYDIR, f"key_{seed}.pickle")
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    f, g, F, G, tries = keygen(np.random.default_rng(seed))
    h = [int(x) for x in negmul(g, polyinv(f))]
    pickle.dump((f, g, F, G, h, tries), open(p, "wb")); return f, g, F, G, h, tries

# ---------- reference arithmetic ----------
def mkroots():
    R = {}
    for n, ws in roots_dict.items():
        out = []
        for w in ws:
            k = round(cmath.phase(w) * n / math.pi)
            r = mp.expjpi(mp.mpf(k) / n)
            assert abs(complex(r) - w) < 2**-50
            out.append(r)
        R[n] = out
    return R
def rsplit(f, R):
    n = len(f); w = R[n]; h = n // 2
    return [[(f[2*i] + f[2*i+1]) / 2 for i in range(h)], [(f[2*i] - f[2*i+1]) / 2 * mp.conj(w[2*i]) for i in range(h)]]
def rmerge(f0, f1, R):
    n = 2 * len(f0); w = R[n]; f = [0] * n
    for i in range(n // 2):
        x = w[2*i] * f1[i]; f[2*i] = f0[i] + x; f[2*i+1] = f0[i] - x
    return f
def rfft(f, R):
    n = len(f)
    if n > 2: return rmerge(rfft(f[0::2], R), rfft(f[1::2], R), R)
    return [mp.mpc(f[0], f[1]), mp.mpc(f[0], -f[1])]
def rifft(F_, R):
    n = len(F_)
    if n > 2:
        a, b = rsplit(F_, R); a = rifft(a, R); b = rifft(b, R); out = [0] * n; out[0::2] = a; out[1::2] = b; return out
    return [F_[0].real, F_[0].imag]
def rtree(Gm, R, sigma, stats):
    n = len(Gm[0][0])
    D00 = Gm[0][0]; L10 = [Gm[1][0][i] / Gm[0][0][i] for i in range(n)]
    D11 = [Gm[1][1][i] - L10[i] * mp.conj(L10[i]) * Gm[0][0][i] for i in range(n)]
    if n > 2:
        d00, d01 = rsplit(D00, R); d10, d11 = rsplit(D11, R)
        return [L10, rtree([[d00, d01], [[mp.conj(x) for x in d01], d00]], R, sigma, stats),
                     rtree([[d10, d11], [[mp.conj(x) for x in d11], d10]], R, sigma, stats)]
    stats["leaf_imag"] = max(stats.get("leaf_imag", 0), abs(D00[0].imag), abs(D11[0].imag))
    return [L10, [sigma / mp.sqrt(D00[0].real)], [sigma / mp.sqrt(D11[0].real)]]
def rsample(t, T, R, zs, out):
    """ffsampling_fft with the integers replaced by the recorded ones (iterator zs); logs (centre, imag, sigma)."""
    n = len(t[0])
    if n > 1:
        l10, T0, T1 = T
        a, b = rsample(rsplit(t[1], R), T1, R, zs, out); z1 = rmerge(a, b, R)
        t0b = [t[0][i] + (t[1][i] - z1[i]) * l10[i] for i in range(n)]
        a, b = rsample(rsplit(t0b, R), T0, R, zs, out); z0 = rmerge(a, b, R)
        return [z0, z1]
    z = []
    for j in (0, 1):
        out.append((t[j][0].real, abs(t[j][0].imag), T[0])); z.append([mp.mpc(next(zs))])
    return z

class Ref:
    def __init__(self, key, prec):
        mp.mp.prec = prec
        f, g, F, G = key[:4]
        self.R = mkroots(); self.stats = {}
        B = [[g, [-x for x in f]], [G, [-x for x in F]]]
        self.Bf = [[rfft(p, self.R) for p in row] for row in B]
        Gm = [[[sum(self.Bf[i][k][x] * mp.conj(self.Bf[j][k][x]) for k in (0, 1)) for x in range(N)] for j in (0, 1)] for i in (0, 1)]
        self.sigma = mp.mpf(eb.SIGMA)            # the scheme's sigma is the binary64 constant, taken exactly
        self.T = rtree(Gm, self.R, self.sigma, self.stats)
    def run(self, point, zlist):
        [[a, b], [c, d]] = self.Bf; pf = rfft(point, self.R)
        t = [[pf[i] * d[i] / Q for i in range(N)], [-pf[i] * b[i] / Q for i in range(N)]]
        log = []; z = rsample(t, self.T, self.R, iter(zlist), log)
        v0 = rifft([z[0][i] * a[i] + z[1][i] * c[i] for i in range(N)], self.R)
        v1 = rifft([z[0][i] * b[i] + z[1][i] * d[i] for i in range(N)], self.R)
        return log, v0, v1

# ---------- instrumented binary64 run (pinned code; only the call into samplerz is wrapped) ----------
_rec = []
_orig = sz.samplerz
def _wrap(mu, sigma, sigmin, randombytes=os.urandom):
    z = _orig(mu, sigma, sigmin, randombytes); _rec.append((mu, sigma, z)); return z
ffs.samplerz = _wrap
def extract64(B0_fft, T_fft, point):
    [[a, b], [c, d]] = B0_fft; pf = fft(point)
    t0 = [(pf[i] * d[i]) / Q for i in range(N)]; t1 = [(-pf[i] * b[i]) / Q for i in range(N)]
    _rec.clear(); z = ffsampling_fft([t0, t1], T_fft, eb.SIGMIN, os.urandom)
    v0 = ifft(add_fft(mul_fft(z[0], a), mul_fft(z[1], c))); v1 = ifft(add_fft(mul_fft(z[0], b), mul_fft(z[1], d)))
    return list(_rec), v0, v1

def call_order(n):
    """(component, coefficient index) of the integer returned by each samplerz call, in call order.
    split_fft/merge_fft are the FFT images of even/odd coefficient split/merge, so the leaf integers ARE the
    coefficients of z0, z1 in a fixed permutation; no arithmetic is needed to recover z."""
    def rec(p0, p1):
        if len(p0) == 1: return [p0[0], p1[0]]
        return rec(p1[0::2], p1[1::2]) + rec(p0[0::2], p0[1::2])
    return rec([(0, i) for i in range(n)], [(1, i) for i in range(n)])
ORDER = call_order(N)
def exmul(a, b):
    """exact product in Z[x]/(x^N+1), Python integers"""
    r = np.zeros(2 * N, dtype=object); a = np.array(a, dtype=object)
    for i, bi in enumerate(b):
        if bi: r[i:i+N] += a * bi
    return [int(r[i] - r[i+N]) for i in range(N)]
def exact_zB(zlist, key):
    f, g, F, G = key[:4]; z = [[0] * N, [0] * N]
    for (c, i), v in zip(ORDER, zlist): z[c][i] = v
    v0 = [x + y for x, y in zip(exmul(z[0], g), exmul(z[1], G))]
    v1 = [-x - y for x, y in zip(exmul(z[0], f), exmul(z[1], F))]
    return v0 + v1

def lg(x): return float(mp.log(x, 2)) if x > 0 else None

def compare(rec, v0, v1, ref, point, key=None):
    log, r0, r1 = ref.run(point, [z for _, _, z in rec])
    ce = [abs(mp.mpf(rec[i][0]) - log[i][0]) for i in range(len(rec))]
    we = [abs(mp.mpf(rec[i][1]) - log[i][2]) / log[i][2] for i in range(len(rec))]
    lo = min(min(l[2] for l in log) - mp.mpf(eb.SIGMIN), mp.mpf(min(r[1] for r in rec)) - mp.mpf(eb.SIGMIN))
    hi = min(mp.mpf(sz.MAX_SIGMA) - max(l[2] for l in log), mp.mpf(sz.MAX_SIGMA) - mp.mpf(max(r[1] for r in rec)))
    ic = max(range(len(ce)), key=lambda i: ce[i])
    pre = [abs(mp.mpf(x) - y) for x, y in zip(v0 + v1, r0 + r1)]
    refint = [int(mp.nint(y)) for y in r0 + r1]
    out = {"centre_err_log2_max": lg(max(ce)), "centre_err_log2_mean": lg(sum(ce) / len(ce)), "centre_err_argmax_call": ic,
           "centre_abs_max": float(max(abs(l[0]) for l in log)), "centre_ref_imag_log2_max": lg(max(l[1] for l in log)),
           "width_relerr_log2_max": lg(max(we)), "width_relerr_log2_mean": lg(sum(we) / len(we)),
           "margin_sigma_minus_sigmin": float(lo), "margin_maxsigma_minus_sigma": float(hi),
           "prerounding_err_log2_max": lg(max(pre)), "prerounding_abs_max": float(max(abs(y) for y in r0 + r1)),
           "prerounding_ref_dist_to_integer_log2_max": lg(max(abs(y - n) for y, n in zip(r0 + r1, refint))),
           "prerounding_b64_margin_to_half_min": float(min(0.5 - abs(x - round(x)) for x in v0 + v1)),
           "rounded_preimage_equals_rounded_reference": [int(round(x)) for x in v0 + v1] == refint, "calls": len(rec),
           "centre_ref_at_worst_call": float(log[ic][0]), "centre_relerr_log2_at_worst_call": lg(ce[ic] / abs(log[ic][0]))}
    if key is not None:
        ex = exact_zB([z for _, _, z in rec], key)
        out["rounded_preimage_equals_exact_integer_zB"] = [int(round(x)) for x in v0 + v1] == ex
        out["prerounding_err_vs_exact_integer_log2_max"] = lg(max(abs(mp.mpf(x) - e) for x, e in zip(v0 + v1, ex)))
    return out, ce, we

if __name__ == "__main__":
    if _argv[1] == "--replay":
        tr = json.load(open(_argv[2])); prec = int(_argv[3])
        key = getkey(tr["seed"]); ref = Ref(key, prec)
        rec = [(float.fromhex(m), float.fromhex(s), z) for m, s, z in tr["calls"]]
        v0 = [float.fromhex(x) for x in tr["v0"]]; v1 = [float.fromhex(x) for x in tr["v1"]]
        out, ce, we = compare(rec, v0, v1, ref, hid(tr["identity"]), key)
        out.update({"prec": prec, "seed": tr["seed"], "identity": tr["identity"], "leaf_imag_log2": lg(ref.stats["leaf_imag"])})
        print(json.dumps(out, indent=1)); sys.exit()
    seed, nid = int(_argv[1]), int(_argv[2]); prec = int(_argv[3]) if len(_argv) > 3 else 200
    key = getkey(seed); f, g, F, G, h = key[:5]
    assert eb.MODE == "falcon"
    B0 = [[g, [-x for x in f]], [G, [-x for x in F]]]
    B0_fft = [[fft(p) for p in row] for row in B0]
    T = ffldl_fft([[fft(p) for p in row] for row in gram(B0)]); normalize_tree(T, eb.SIGMA)
    ref = Ref(key, prec)
    res = {"seed": seed, "keygen_tries": key[5], "prec": prec, "sigma": eb.SIGMA, "sigmin": eb.SIGMIN, "max_sigma": sz.MAX_SIGMA,
           "leaf_imag_log2": lg(ref.stats["leaf_imag"]), "ids": []}
    worst = None
    for i in range(nid):
        point = hid(i); rec, v0, v1 = extract64(B0_fft, T, point)
        s1 = [point[k] - int(round(v0[k])) for k in range(N)]; s2 = [-int(round(x)) for x in v1]
        ok = not ((np.array(s1, dtype=np.int64) + negmul(s2, h) - np.array(point)) % Q).any()
        out, ce, we = compare(rec, v0, v1, ref, point, key); out["identity"] = i; out["preimage_relation_holds"] = bool(ok)
        res["ids"].append(out)
        if worst is None or out["centre_err_log2_max"] > worst[0]:
            worst = (out["centre_err_log2_max"], {"seed": seed, "identity": i, "calls": [(m.hex(), s.hex(), z) for m, s, z in rec],
                                                  "v0": [float(x).hex() for x in v0], "v1": [float(x).hex() for x in v1]})
        print(seed, i, out["centre_err_log2_max"], out["width_relerr_log2_max"], out["prerounding_err_log2_max"], flush=True)
    outp = _argv[4] if len(_argv) > 4 else f"refcmp_seed{seed}.json"
    json.dump(res, open(outp, "w"), indent=1); json.dump(worst[1], open(outp.replace(".json", "_worsttrace.json"), "w"))
