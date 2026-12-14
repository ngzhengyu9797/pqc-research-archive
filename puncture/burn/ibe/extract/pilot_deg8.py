#!/usr/bin/env python3
"""N = 2048 pilot: what falcon.py's binary64 reduction loop does at one degree on one candidate (PILOT_N2048.md 2).
usage: FALCON_PY=... Q2048=q python3 pilot_deg8.py seed proposal_index degree cap
Replays np.random.default_rng(seed) to the given proposal (1-based), runs the solver with the float loop given 10^6
passes everywhere except that at `degree` the input is captured: the float loop is traced for at most `cap` passes
(max coefficient bits every 50 passes), and the exact reduction of n2048.py is applied to the same input."""
import sys, json
from fractions import Fraction
import n2048
from n2048 import eb, ntrugen, bitsize, fft, ifft, add_fft, mul_fft, adj_fft, div_fft, karamul
import numpy as np
from math import sqrt
seed, idx, DEG, CAP = [int(x) for x in sys.argv[1:5]]
rng = np.random.default_rng(seed); sig = 1.17 * sqrt(eb.Q / (2 * eb.N))
for _ in range(idx):
    f = [int(x) for x in np.rint(rng.normal(0, sig, eb.N))]; g = [int(x) for x in np.rint(rng.normal(0, sig, eb.N))]
fl = lambda r: float(r) if r < 2 ** 64 else "2^%d" % (r.numerator.bit_length() - r.denominator.bit_length())
bs = lambda p: max(bitsize(min(p)), bitsize(max(p))); out = {}
_red = n2048.reduce; n2048.LIMIT = lambda n, gap: 10 ** 6
def red(f, g, F, G):
    if len(f) != DEG: return _red(f, g, F, G)
    n = DEG; F0, G0 = list(F), list(G); size = max(53, bs(f), bs(g)); mb = lambda: max(max(map(abs, F)), max(map(abs, G))).bit_length()
    fa = fft([e >> (size - 53) for e in f]); ga = fft([e >> (size - 53) for e in g]); den = add_fft(mul_fft(fa, adj_fft(fa)), mul_fft(ga, adj_fft(ga)))
    tr = {0: mb()}; p = 0; done = False
    while p < CAP:
        Size = max(53, bs(F), bs(G))
        if Size < size: done = True; break
        Fa = fft([e >> (Size - 53) for e in F]); Ga = fft([e >> (Size - 53) for e in G])
        k = [int(round(e)) for e in ifft(div_fft(add_fft(mul_fft(Fa, adj_fft(fa)), mul_fft(Ga, adj_fft(ga))), den))]
        if all(e == 0 for e in k): done = True; break
        fk = karamul(f, k); gk = karamul(g, k)
        for i in range(n): F[i] -= fk[i] << (Size - size); G[i] -= gk[i] << (Size - size)
        p += 1
        if p % 50 == 0: tr[p] = mb()
    tr[p] = mb()
    Fe, Ge = n2048.reduce_exact(f, g, F0, G0); num, det = n2048.projection(f, g, Fe, Ge); num2, det2 = n2048.projection(f, g, F, G)
    out.update({"degree": n, "bits f,g": max(bs(f), bs(g)), "bits F,G in": tr[0], "float loop passes": p, "float loop stopped by itself": done, "limit 4 + gap // 16": 4 + (max(53, bs(F0), bs(G0)) - size) // 16,
                "float loop max coefficient bits by pass": tr, "float loop final exact residual max |num/det|": fl(max(abs(Fraction(x, det2)) for x in num2)),
                "binary64 den min, max": [min(abs(z) for z in den), max(abs(z) for z in den)],
                "exact: bits F,G out": max(max(map(abs, Fe)), max(map(abs, Ge))).bit_length(), "exact: residual max |num/det|": fl(max(abs(Fraction(x, det)) for x in num))})
    return Fe, Ge
ntrugen.reduce = red
F, G = ntrugen.ntru_solve(f, g)
out["f G - g F = q after continuing from the exact result"] = [x - y for x, y in zip(karamul(f, G), karamul(g, F))] == [eb.Q] + [0] * (eb.N - 1)
out["max |F|, |G|"] = [max(map(abs, F)), max(map(abs, G))]
print(json.dumps(out))
