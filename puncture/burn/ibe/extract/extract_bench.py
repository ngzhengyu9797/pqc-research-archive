#!/usr/bin/env python3
"""Measure identity-key extraction for the identity-based burn pool at N = 1024, q = 8380417.

Uses the Falcon reference Python code (github.com/tprest/falcon.py, commit 5145a81) for the NTRU equation
solver, the LDL tree and fast Fourier sampling, with the modulus replaced. This is pure Python: the time per
extraction is an UPPER figure for this code, not what a C implementation would cost.
Not constant-time, not audited, floating point in 53-bit doubles as in Falcon (precision at this larger q
was not analysed).

usage: FALCON_PY=/path/to/falcon.py python3 extract_bench.py [batch] [keyfile]
"""
import sys, os, time, json, hashlib, pickle
from math import sqrt, log2, pi, e
import numpy as np
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import ntrugen
from fft import fft, ifft, add_fft, mul_fft, sub
from ffsampling import gram, ffldl_fft, ffsampling_fft
from falcon import normalize_tree

N, Q = 1024, 8380417
import samplerz as _sz
from math import log
MODE = os.environ.get("SIGMA_MODE", "design")
if MODE == "falcon":
    SIGMIN = 1.298280334344292             # Falcon-1024 ratio sigma / (1.17 sqrt(q)); Falcon's own base sampler
else:
    # design value of ../params.py: smoothing factor (1/pi) sqrt(ln(4N(1 + 2^64)) / 2), i.e. epsilon = 2^-64
    SIGMIN = (1/pi) * sqrt(log(4*N*(1 + 2.0**64)) / 2)
    # Falcon's base sampler only covers leaf widths up to 1.8205; here leaves reach SIGMIN * 1.17^2, so the
    # reverse cumulative table is regenerated for a wider half-Gaussian (same 72-bit precision).
    import mpmath as mp
    mp.mp.prec = 300
    _sz.MAX_SIGMA = SIGMIN * 1.17**2 + 0.001
    _sz.INV_2SIGMA2 = 1 / (2 * _sz.MAX_SIGMA**2)
    _rho = [mp.exp(-mp.mpf(z)**2 / (2 * mp.mpf(_sz.MAX_SIGMA)**2)) for z in range(0, 200)]
    _tot = sum(_rho); _tab = []
    for k in range(1, 200):
        v = int(mp.floor(sum(_rho[k:]) / _tot * 2**72))
        if v == 0: break
        _tab.append(v)
    _sz.RCDT = _tab
SIGMA = SIGMIN * 1.17 * sqrt(Q)
ntrugen.q = Q

def negmul(a, b):
    """a * b mod (x^N + 1, Q), int64 exact (b reduced mod Q, |a| < 2^17)."""
    a = np.array(a, dtype=np.int64); b = np.array(b, dtype=np.int64) % Q
    lo, hi = b & 0xFFF, b >> 12            # split so that convolution sums stay below 2^63
    def conv(x, y):
        c = np.convolve(x, y); r = c[:N].copy(); r[:N-1] -= c[N:]; return r % Q
    return (conv(a, lo) + (conv(a, hi) << 12)) % Q

def invertible(p):
    """True iff p is invertible in Z_Q[x]/(x^N+1): no zero among its values at the 2N-th primitive roots."""
    g = next(x for x in range(2, 100) if pow(x, (Q-1)//2, Q) != 1 and pow(pow(x, (Q-1)//(2*N), Q), N, Q) == Q-1)
    w = pow(g, (Q-1)//(2*N), Q)
    roots = np.array([pow(w, 2*i+1, Q) for i in range(N)], dtype=np.int64)
    acc = np.zeros(N, dtype=np.int64)
    for c in reversed(p): acc = (acc * roots + int(c)) % Q
    return bool(np.all(acc != 0))

def polyinv(f):
    """inverse of f in Z_Q[x]/(x^N+1) by evaluation / interpolation at the roots (O(N^2), done once)."""
    g = next(x for x in range(2, 100) if pow(x, (Q-1)//2, Q) != 1 and pow(pow(x, (Q-1)//(2*N), Q), N, Q) == Q-1)
    w = pow(g, (Q-1)//(2*N), Q)
    roots = [pow(w, 2*i+1, Q) for i in range(N)]
    r = np.array(roots, dtype=np.int64); acc = np.zeros(N, dtype=np.int64)
    for c in reversed(f): acc = (acc * r + int(c)) % Q
    vals = [pow(int(v), Q-2, Q) for v in acc]
    # interpolation: coefficient k = N^-1 * sum_i vals_i * roots_i^-k
    rinv = np.array([pow(x, Q-2, Q) for x in roots], dtype=np.int64)
    out = []; pw = np.ones(N, dtype=np.int64); v = np.array(vals, dtype=np.int64); ninv = pow(N, Q-2, Q)
    for k in range(N):
        out.append(int(sum(int(x) for x in (v * pw) % Q) % Q) * ninv % Q); pw = (pw * rinv) % Q
    return out

def keygen(rng):
    sig_fg = 1.17 * sqrt(Q / (2*N))
    tries = 0
    while True:
        tries += 1
        # f, g: rounded continuous Gaussians (benchmark shortcut; Falcon sums table-sampled discrete Gaussians)
        f = [int(x) for x in np.rint(rng.normal(0, sig_fg, N))]
        g = [int(x) for x in np.rint(rng.normal(0, sig_fg, N))]
        if ntrugen.gs_norm(f, g, Q) > (1.17 ** 2) * Q: continue
        if not (invertible(f) and invertible(g)): continue      # g invertible as well: h must be a unit
        try:
            F, G = ntrugen.ntru_solve(f, g)
            return f, g, [int(c) for c in F], [int(c) for c in G], tries
        except ValueError:
            continue

def hid(i):
    """Hid(i): N coefficients uniform mod Q by rejection from SHAKE256."""
    out = []; ctr = 0
    while len(out) < N:
        buf = hashlib.shake_256(b"IB-BP Hid" + i.to_bytes(4, "little") + ctr.to_bytes(4, "little")).digest(3 * 2048)
        for k in range(0, len(buf), 3):
            x = int.from_bytes(buf[k:k+3], "little") & 0x7FFFFF
            if x < Q: out.append(x)
        ctr += 1
    return out[:N]

def extract(B0_fft, T_fft, point):
    """Falcon __sample_preimage__ with modulus Q: returns short (s1, s2) with s1 + s2 h = point mod Q."""
    [[a, b], [c, d]] = B0_fft
    point_fft = fft(point)
    t0_fft = [(point_fft[i] * d[i]) / Q for i in range(N)]
    t1_fft = [(-point_fft[i] * b[i]) / Q for i in range(N)]
    z_fft = ffsampling_fft([t0_fft, t1_fft], T_fft, SIGMIN, os.urandom)
    v0_fft = add_fft(mul_fft(z_fft[0], a), mul_fft(z_fft[1], c))
    v1_fft = add_fft(mul_fft(z_fft[0], b), mul_fft(z_fft[1], d))
    v0 = [int(round(x)) for x in ifft(v0_fft)]
    v1 = [int(round(x)) for x in ifft(v1_fft)]
    return sub(point, v0), [-x for x in v1]

# --- encodings of the stored half s2 ---
def rice_encode(s, k):
    bits = []
    for x in s:
        a = abs(x); bits.append(1 if x < 0 else 0)
        bits.extend((a >> j) & 1 for j in range(k))
        bits.extend([0] * (a >> k)); bits.append(1)
    bits.extend([0] * (-len(bits) % 8))
    return bytes(int("".join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits), 8))

def rice_decode(buf, k, n):
    bits = [int(c) for byte in buf for c in format(byte, "08b")]; p = 0; out = []
    for _ in range(n):
        sgn = bits[p]; p += 1
        a = sum(bits[p + j] << j for j in range(k)); p += k
        hi = 0
        while bits[p] == 0: hi += 1; p += 1
        p += 1
        a |= hi << k; out.append(-a if sgn else a)
    return out

if __name__ == "__main__":
    batch = int(sys.argv[1]) if len(sys.argv) > 1 else 256
    keyfile = sys.argv[2] if len(sys.argv) > 2 else "bench_key.pickle"
    res = {"mode": MODE, "leaf_sigma_max": _sz.MAX_SIGMA, "rcdt_len": len(_sz.RCDT), "N": N, "q": Q, "sigma": SIGMA, "sigmin": SIGMIN, "batch": batch}
    if os.path.exists(keyfile):
        f, g, F, G, h = pickle.load(open(keyfile, "rb")); res["keygen_s"] = None
    else:
        t = time.perf_counter()
        f, g, F, G, tries = keygen(np.random.default_rng())
        h = [int(x) for x in negmul(g, polyinv(f))]
        res["keygen_s"] = time.perf_counter() - t; res["keygen_tries"] = tries
        pickle.dump((f, g, F, G, h), open(keyfile, "wb"))
    assert all(int(x) == 0 for x in (negmul(f, h) - np.array(g)) % Q), "h f != g"
    t = time.perf_counter()
    B0 = [[g, [-x for x in f]], [G, [-x for x in F]]]
    B0_fft = [[fft(p) for p in row] for row in B0]
    T_fft = ffldl_fft([[fft(p) for p in row] for row in gram(B0)])
    normalize_tree(T_fft, SIGMA)
    res["tree_s"] = time.perf_counter() - t
    times, sizes, sq, s2_all, maxabs, keys = [], {k: [] for k in (10, 11, 12, 13)}, [], [], 0, []
    for i in range(batch):
        point = hid(i)
        t = time.perf_counter()
        s1, s2 = extract(B0_fft, T_fft, point)
        times.append(time.perf_counter() - t)
        chk = (np.array(s1, dtype=np.int64) + negmul(s2, h) - np.array(point)) % Q
        assert not chk.any(), "s1 + s2 h != Hid(i)"
        sq.append(sum(x*x for x in s1) + sum(x*x for x in s2))
        maxabs = max(maxabs, max(abs(x) for x in s2))
        for k in sizes:
            enc = rice_encode(s2, k); sizes[k].append(len(enc))
            if i < 8: assert rice_decode(enc, k, N) == s2
        s2_all.extend(s2)
        if i < 64: keys.append((s1, s2))
    # decryption check for the two rep = 1 rows of the parameter table (first 256 coefficients carry the message)
    rng = np.random.default_rng(1)
    def comp(x, d): return ((x.astype(np.int64) << d) + Q//2) // Q % (1 << d)
    def decomp(y, d): return (y.astype(np.int64) * Q + (1 << (d-1))) >> d
    res["decrypt"] = {}
    for name, du, dv, draw in (("ternary du=22 dv=4", 22, 4, lambda n: rng.integers(-1, 2, n)),
                               ("binomial var 1 du=23 dv=4", 23, 4, lambda n: rng.integers(0, 2, (2, n)).sum(0) - rng.integers(0, 2, (2, n)).sum(0))):
        errs = 0; worst = 0; trials = min(batch, 64); sqsum = 0.0
        for i in range(trials):
            point = hid(i); _, s2 = keys[i]
            r, e1, e2 = draw(N), draw(N), draw(256); m = rng.integers(0, 2, 256)
            u = comp((negmul(r, h) + e1) % Q, du)
            v = comp((negmul(r, point)[:256] + e2 + m * ((Q+1)//2)) % Q, dv)
            w = (decomp(v, dv) - negmul(s2, decomp(u, du))[:256]) % Q
            dec = ((w + Q//4) % Q) // ((Q+1)//2)
            errs += int((dec != m).sum())
            noise = (w - m * ((Q+1)//2)) % Q; noise = np.minimum(noise, Q - noise); worst = max(worst, int(noise.max())); sqsum += float((noise.astype(np.float64)**2).sum())
        res["decrypt"][name] = {"trials": trials, "bit_errors": errs, "worst_noise_over_q4": worst / (Q/4),
                                "noise_rms_over_q4": sqrt(sqsum / (trials*256)) / (Q/4)}
    times = np.array(times); s2a = np.array(s2_all, dtype=np.float64)
    res["extract_s_mean"] = float(times.mean()); res["extract_s_median"] = float(np.median(times))
    res["extract_s_min"] = float(times.min()); res["extract_s_max"] = float(times.max())
    res["extract_total_s"] = float(times.sum())
    res["norm_ratio_mean"] = float(np.mean(np.sqrt(sq)) / (SIGMA * sqrt(2*N)))    # expected about 1
    res["norm_ratio_max"] = float(np.max(np.sqrt(sq)) / (SIGMA * sqrt(2*N)))
    res["s2_std"] = float(s2a.std()); res["s2_max_abs"] = int(maxabs)
    res["s2_gaussian_entropy_bytes"] = N * 0.5 * log2(2*pi*e*s2a.var()) / 8
    res["s2_fixed_width_bytes"] = N * (1 + int(maxabs).bit_length()) / 8
    res["rice"] = {str(k): {"mean": float(np.mean(v)), "min": int(min(v)), "max": int(max(v))} for k, v in sizes.items()}
    kbest = min(sizes, key=lambda k: np.mean(sizes[k]))
    res["rice_best_k"] = kbest
    res["pool_131072_MiB_mean"] = float(np.mean(sizes[kbest])) * 131072 / 2**20
    res["pool_131072_extract_hours_one_core"] = float(times.mean()) * 131072 / 3600
    print(json.dumps(res, indent=1))
