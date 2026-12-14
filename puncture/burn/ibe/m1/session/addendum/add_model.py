#!/usr/bin/env python3
"""M1 addendum, point 1-2 and the 10^-6 claim.  Recomputes the model nu of ../model.py from scratch, WITHOUT editing it:
  * no prime is skipped (every factor is multiplied in, 256-bit mpmath iv), so no "1 - 1e-60" allowance is needed;
    the frozen allowance iv.mpf([1 - 1e-60, 1]) is the point interval [1, 1] because 1 - 1e-60 == 1.0 in binary64;
  * the skipped set of the frozen program (d * log(p) > 200) is re-enumerated and its loss bounded in exact rationals;
  * endpoints are exported outward (the float below / above the 256-bit endpoint), and compared with ../out/model_1e9.json;
  * tail of the split primes beyond XMAX: the frozen all-integers bound, and a wheel bound mod 4096 * 3 * 5 * 7 (my own,
    elementary: integers = 1 mod 4096 and coprime to 105), both as exact rationals.
usage: python3 add_model.py > out/add_model.json   (about 1 minute)"""
import json, math, time
from fractions import Fraction as Fr
from math import log
import gmpy2
from mpmath import iv, mp, mpf
iv.prec = 256; mp.prec = 256
N = 2048; XMAX = 10 ** 9; SMALL = 10 ** 6
assert (1 - 1e-60) == 1.0                       # the binary64 subtraction done before the interval library sees it
def rd(p):
    d = 1; x = p % (2 * N)
    while x != 1: x = x * x % (2 * N); d *= 2
    return N // d, d
def down(x):                                    # largest binary64 <= x (x an mpf)
    a = float(x); return math.nextafter(a, -math.inf) if mpf(a) > x else a
def up(x):
    a = float(x); return math.nextafter(a, math.inf) if mpf(a) < x else a
def enc(x): return [down(mpf(x.a)), up(mpf(x.b))]
t0 = time.time()
split = [p for p in range(2 * N + 1, XMAX + 1, 2 * N) if gmpy2.is_prime(p)]
small = [p for p in range(3, SMALL) if gmpy2.is_prime(p) and p % (2 * N) != 1]
frozen = json.load(open("../out/model_1e9.json"))
assert len(split) == frozen["split primes below XMAX"]
# ---- the primes the frozen program skipped, and an exact bound for what they lose
skipped = [p for p in small if rd(p)[1] * log(p) > 200]
minQ = min(p ** rd(p)[1] for p in skipped)
loss = len(skipped) * Fr(1024, minQ) ** 2                          # >= sum (r/Q)^2 >= 1 - prod (1-u^2), and >= 1 - prod (1-Q^-2)^r, over the skipped primes (r <= 1024)
out = {"1 - 1e-60 == 1.0 in binary64": True,
       "frozen skip rule d*log(p) > 200": {"primes skipped": len(skipped), "smallest skipped Q (bits)": minQ.bit_length(),
                                           "exact bound count * (1024/minQ)^2 >= sum (r/Q)^2 over skipped, upper (float)": up(mpf(loss.numerator) / loss.denominator),
                                           "bound < 1e-60": loss < Fr(1, 10 ** 60)}}
# ---- tails as exact rationals
t_split = Fr(1, 4096 * (XMAX - 4096)); t_ns = Fr(1, 3 * (SMALL - 1) ** 3)
tail_S = N * t_split + 1024 * t_ns; tail_NR = N * N * t_split + 1024 * 1024 * t_ns
M = 4096 * 105; cls = [c for c in range(1, M, 4096) if math.gcd(c, 105) == 1]; assert len(cls) == 48
# sum over n = c mod M, n > XMAX of 1/n^2 <= 1/(M (XMAX - M)) per class (first term n0 > XMAX: 1/n0^2 + integral bound <= 1/(M (n0 - M)))
w_split = Fr(len(cls), M * (XMAX - M)); wheel_NR = N * N * w_split + 1024 * 1024 * t_ns
fl = lambda x: up(mpf(x.numerator) / x.denominator)
out["tail (exact rationals, floats rounded up)"] = {
    "all integers = 1 mod 4096: 1 - NR_tail <=": fl(tail_NR), "that bound < 1e-6": tail_NR < Fr(1, 10 ** 6),
    "wheel 4096*105 (48 classes): 1 - NR_tail <=": fl(wheel_NR), "wheel bound < 1e-6": wheel_NR < Fr(1, 10 ** 6),
    "1 - S_tail <=": fl(tail_S)}
ivq = lambda x: iv.mpf(x.numerator) / iv.mpf(x.denominator)
names = ["q-unit factor (1-1/q)^(2N)", "solvable, product over p != q", "not refused, product over p != q", "nu(T): q-units, solvable, refused",
         "nu(T) with the products truncated at XMAX (no tail)", "nu(q-units and impossible mod 2)", "nu(q-units and unsolvable)", "nu(q-units and refused)",
         "nu(refused | q-units, solvable)", "nu(T) / nu(q-units, not refused)  (expected refused-solvable per returned key)"]
worst = 0.0
for q in (16760833, 8380417):
    S = iv.mpf(3) / 4; NR = iv.mpf(3) / 4
    for p in small + split:
        if p == q: continue
        r, d = rd(p); Q = iv.mpf(p) ** d
        S *= (1 - 1 / Q ** 2) ** r; u = 1 - (1 - 1 / Q) ** r; NR *= 1 - u * u
    U = (1 - 1 / iv.mpf(q)) ** (2 * N)
    res = {}
    for tag, tNR in (("frozen tail", tail_NR), ("wheel tail", wheel_NR)):
        Sf = S * (1 - ivq(tail_S) * iv.mpf([0, 1])); NRf = NR * (1 - ivq(tNR) * iv.mpf([0, 1]))
        T = U * (Sf - NRf); TX = U * (S - NR)
        vals = [U, Sf, NRf, T, TX, U / 4, U * (1 - Sf), U * (1 - NRf), T / (U * Sf), T / (U * NRf)]
        res[tag] = {k: enc(v) for k, v in zip(names, vals)}
        res[tag]["width of nu(T) (upper)"] = up(mpf(T.b) - mpf(T.a)); res[tag]["width of nu(T) < 1e-6"] = bool(mpf(T.b) - mpf(T.a) < mpf(10) ** -6)
        if tag == "frozen tail":
            cmp = {}
            for k, v in zip(names, vals):
                fa, fb = frozen[str(q)][k]; a, b = mpf(v.a), mpf(v.b)
                cmp[k] = {"frozen": [fa, fb], "frozen lower <= exact lower": bool(mpf(fa) <= a), "frozen upper >= exact upper": bool(mpf(fb) >= b),
                          "outward minus frozen": [res[tag][k][0] - fa, res[tag][k][1] - fb]}
                worst = max(worst, abs(res[tag][k][0] - fa), abs(res[tag][k][1] - fb))
            res["comparison with the frozen export"] = cmp
    out[str(q)] = res
out["largest |outward endpoint - frozen endpoint|"] = worst
out["seconds"] = time.time() - t0
print(json.dumps(out, indent=1))
