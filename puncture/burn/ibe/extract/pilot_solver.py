#!/usr/bin/env python3
"""N = 2048 pilot: bounded NTRU solver experiment (PILOT_N2048.md section 2).
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 pilot_solver.py seed [--diag CAP] [--exact 2,4] [--nolimit] [--f1]
Generates one key with n2048.keygen_bounded from np.random.default_rng(seed) and checks, in exact integers,
f G - g F = q and the size of (F, G).  Prints one JSON record: proposals and refusal reasons, per-degree reduction
statistics (bit gap, passes), and with --diag CAP, for every degree-2/4 reduce call, what falcon.py's original binary64
loop does on the same input within CAP passes (passes used, coefficient bits along the way, same output or not) and
the exact projection residual max |num/det - k| after the exact reduction (must be <= 1/2).
--exact 4: exact reduction at the listed degrees only (default 2,4); --exact 4 reproduces the F1 input to degree 4.
--f1: consume the rng as feas_2048.py did before its first keygen (reproduces the F1 candidates).
--nolimit: the float loop at degree >= 8 is given 10^6 passes (used once, to choose LIMIT)."""
import sys, json, time
from fractions import Fraction
import n2048
from n2048 import eb, ntrugen, bitsize, fft, ifft, add_fft, mul_fft, adj_fft, div_fft, karamul
import numpy as np
a = sys.argv[1:]; seed = int(a[0]); CAP = int(a[a.index("--diag") + 1]) if "--diag" in a else 0
if "--exact" in a: n2048.EXACT_DEGREES = tuple(int(x) for x in a[a.index("--exact") + 1].split(","))
if "--nolimit" in a: n2048.LIMIT = lambda n, gap: 10 ** 6
bs = lambda p: max(bitsize(min(p)), bitsize(max(p)))
def original(f, g, F, G, cap):
    """falcon.py ntrugen.reduce, verbatim arithmetic, with a pass cap and a trace of max coefficient bit length"""
    F, G = list(F), list(G); n = len(f); size = max(53, bs(f), bs(g)); mb = lambda: max(max(abs(x) for x in F), max(abs(x) for x in G)).bit_length()
    fa = fft([e >> (size - 53) for e in f]); ga = fft([e >> (size - 53) for e in g]); den = add_fft(mul_fft(fa, adj_fft(fa)), mul_fft(ga, adj_fft(ga)))
    trace = {0: mb()}; p = 0
    while 1:
        Size = max(53, bs(F), bs(G))
        if Size < size: break
        Fa = fft([e >> (Size - 53) for e in F]); Ga = fft([e >> (Size - 53) for e in G])
        k = [int(round(e)) for e in ifft(div_fft(add_fft(mul_fft(Fa, adj_fft(fa)), mul_fft(Ga, adj_fft(ga))), den))]
        if all(e == 0 for e in k): break
        if p == cap: return None, None, p, trace, [abs(z) for z in den]
        fk = karamul(f, k); gk = karamul(g, k)
        for i in range(n): F[i] -= fk[i] << (Size - size); G[i] -= gk[i] << (Size - size)
        p += 1
        if p in (10, 100, 1000, 3000, 10000, 30000): trace[p] = mb()
    return F, G, p, trace, [abs(z) for z in den]
diag = []
if CAP:
    _re = n2048.reduce_exact
    def re2(f, g, F, G):
        Fo, Go, p, tr, den = original(f, g, F, G, CAP); F2, G2 = _re(f, g, F, G)
        num, det = n2048.projection(f, g, F2, G2); res = max(abs(Fraction(x, det)) for x in num)
        num0, det0 = n2048.projection(f, g, F, G)
        diag.append({"degree": len(f), "bits f,g": max(bs(f), bs(g)), "bits F,G in": max(bs(F), bs(G)), "bits F,G exact out": max(bs(F2), bs(G2)),
                     "exact residual max |num/det - k|": float(res), "residual <= 1/2": res <= Fraction(1, 2),
                     "max |k| bits": max(abs(n2048._rdiv(x, det0)) for x in num0).bit_length(),
                     "original passes": p, "original finished": Fo is not None, "original same output": (Fo == F2 and Go == G2) if Fo is not None else None,
                     "original max coefficient bits by pass": tr, "binary64 den: min, max": [min(den), max(den)]})
        return F2, G2
    n2048.reduce_exact = re2
log = []; t = time.time(); rng = np.random.default_rng(seed)
if "--f1" in a: rng.integers(-100, 101, eb.N); rng.integers(-100, 101, eb.N)      # feas_2048.py drew its FFT self-test vectors from the same rng first
f, g, F, G, tries = n2048.keygen_bounded(rng, log); dt = time.time() - t
N, Q = eb.N, eb.Q
lhs = [x - y for x, y in zip(karamul(f, G), karamul(g, F))]; c0 = lhs == [Q] + [0] * (N - 1)
st = {}
for n, gap, p, kind in n2048.STATS:
    s = st.setdefault(n, {"calls": 0, "max gap bits": 0, "max passes": 0, "limit": 0, "kind": kind}); s["calls"] += 1; s["limit"] = max(s["limit"], 4 + gap // 16)
    s["max gap bits"] = max(s["max gap bits"], gap); s["max passes"] = max(s["max passes"], p)
reasons = {}
for r in log: reasons[r.split(":")[0]] = reasons.get(r.split(":")[0], 0) + 1
print(json.dumps({"seed": seed, "N": N, "q": Q, "proposals": tries, "reasons": reasons, "reduce limit messages": [r for r in log if r.startswith("reduce")],
                  "f G - g F = q (exact)": c0, "gs_norm / q": ntrugen.gs_norm(f, g, Q) / Q, "max |F|, |G|": [max(map(abs, F)), max(map(abs, G))],
                  "max |f|, |g|": [max(map(abs, f)), max(map(abs, g))], "seconds": dt, "reduce stats by degree": {str(k): v for k, v in sorted(st.items())}, "diag": diag}))
import pickle, os
h = [int(x) for x in eb.negmul(g, eb.polyinv(f))]
pickle.dump((f, g, F, G, h, tries), open(os.path.join(os.environ["KEYDIR"], "key_%d.pickle" % (seed if "--f1" not in a else -seed)), "wb"))     # F1 stream stored under -seed
