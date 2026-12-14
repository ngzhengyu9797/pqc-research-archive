#!/usr/bin/env python3
"""M1 part B: the independent-residue model nu for the pre-filter refusal events, with outward-rounded (mpmath iv)
arithmetic, and the constants of the equidistribution lemma (FROZEN_DERIVATION.md, sections B.1-B.4).

Model nu: for every prime ideal P of R = Z[x]/(x^2048 + 1) the events {f in P}, {g in P} are independent with
probability 1/N(P).  Above an odd rational prime p there are r = 2048/d primes of norm p^d, d = ord(p mod 4096);
above 2 there is one prime, of norm 2.
  solvable      (f, g) = R                       prod_p (1 - Q^-2)^r
  not refused   gcd(n(f), n(g)) = 1              prod_p (1 - u^2),  u = 1 - (1 - 1/Q)^r
  q-units       f, g in no prime above q         (1 - 1/q)^(2N)     (q = 1 mod 4096: 2048 primes of norm q)
  T = q-units and solvable and refused:  nu(T) = (1 - 1/q)^(2N) [ prod_{p != q} (1 - Q^-2)^r  -  prod_{p != q} (1 - u^2) ]
Primes: every prime below SMALL (all residue classes), and the completely split primes (p = 1 mod 4096) below XMAX
found by Miller-Rabin-free trial (gmpy2.is_prime is deterministic below 2^64).  Tail p > XMAX (and the classes left out
above SMALL) is enclosed by the elementary bound  sum_{n = 1 mod 4096, n > X} 1/n^2 <= 1/(4096 (X - 4096)).
usage: python3 model.py [XMAX=10^9]"""
import sys, json, time
from math import log
import gmpy2
from mpmath import iv, mp, mpf
iv.prec = 200; mp.prec = 200
N = 2048; XMAX = int(float(sys.argv[1])) if len(sys.argv) > 1 else 10 ** 9; SMALL = 10 ** 6
def rd(p):
    d = 1; x = p % (2 * N)
    while x != 1: x = x * x % (2 * N); d *= 2          # the group (Z/4096)^* has exponent 1024: the order is a power of two
    return N // d, d
t0 = time.time()
split = [p for p in range(2 * N + 1, XMAX + 1, 2 * N) if gmpy2.is_prime(p)]
small = [p for p in range(3, SMALL) if gmpy2.is_prime(p) and p % (2 * N) != 1]
def factors(p, r, d):
    Q = iv.mpf(p) ** d
    s = (1 - 1 / Q ** 2) ** r; u = 1 - (1 - 1 / Q) ** r
    return s, 1 - u * u
def lo(x): return mpf(x.a)
def hi(x): return mpf(x.b)
out = {"N": N, "XMAX": XMAX, "SMALL": SMALL, "split primes below XMAX": len(split), "first split primes": split[:8]}
# --- tails, valid for both q ---
# split primes above XMAX:  sum 1/p^2 <= 1/(4096 (XMAX - 4096))
t_split = iv.mpf(1) / (4096 * (XMAX - 4096))
# non-split odd primes above SMALL: d >= 2, r <= 1024, Q >= p^2:  u <= r/Q <= 1024/p^2, r/Q^2 <= 1024/p^4;  sum_{n > X} n^-4 <= 1/(3 (X-1)^3)
t_ns = iv.mpf(1) / (3 * iv.mpf(SMALL - 1) ** 3)
tail_S = N * t_split + 1024 * t_ns                  # 1 - prod_tail (1 - Q^-2)^r  <=  sum r / Q^2
tail_NR = N * N * t_split + 1024 * 1024 * t_ns      # 1 - prod_tail (1 - u^2)     <=  sum u^2 <= sum (r/Q)^2
out["tail bounds (upper)"] = {"1 - S_tail": float(hi(tail_S)), "1 - NR_tail": float(hi(tail_NR))}
for q in (16760833, 8380417):
    assert q % (2 * N) == 1 and gmpy2.is_prime(q)
    S = iv.mpf(3) / 4; NR = iv.mpf(3) / 4; per = {}
    for p in small + split:
        if p == q: continue
        r, d = rd(p)
        if d * log(p) > 200: continue                # Q > e^200: the factor differs from 1 by < 1e-80; left to the enclosure below
        s, n = factors(p, r, d); S *= s; NR *= n
        if p in (12289, 40961, 61441, 65537, 86017, 114689, 147457, 8191): per[p] = {"r": r, "d": d, "P(p | n(f))": float(hi(1 - (1 - 1 / iv.mpf(p) ** d) ** r)), "1 - nonrefusal factor": float(hi(1 - n))}
    # primes with Q > e^200 skipped above: their total is < 1e-60 (r <= 1024, Q > e^200, fewer than SMALL primes); widen
    S = S * iv.mpf([1 - 1e-60, 1]); NR = NR * iv.mpf([1 - 1e-60, 1])
    Sfull = S * iv.mpf([lo(1 - tail_S), 1]); NRfull = NR * iv.mpf([lo(1 - tail_NR), 1])
    U = (1 - 1 / iv.mpf(q)) ** (2 * N)
    T = U * (Sfull - NRfull); TX = U * (S - NR)
    out[str(q)] = {
        "q-unit factor (1-1/q)^(2N)": [float(lo(U)), float(hi(U))],
        "solvable, product over p != q": [float(lo(Sfull)), float(hi(Sfull))],
        "not refused, product over p != q": [float(lo(NRfull)), float(hi(NRfull))],
        "nu(T): q-units, solvable, refused": [float(lo(T)), float(hi(T))],
        "nu(T) with the products truncated at XMAX (no tail)": [float(lo(TX)), float(hi(TX))],
        "nu(q-units and impossible mod 2)": [float(lo(U / 4)), float(hi(U / 4))],
        "nu(q-units and unsolvable)": [float(lo(U * (1 - Sfull))), float(hi(U * (1 - Sfull)))],
        "nu(q-units and refused)": [float(lo(U * (1 - NRfull))), float(hi(U * (1 - NRfull)))],
        "nu(refused | q-units, solvable)": [float(lo(T / (U * Sfull))), float(hi(T / (U * Sfull)))],
        "nu(T) / nu(q-units, not refused)  (expected refused-solvable per returned key)": [float(lo(T / (U * NRfull))), float(hi(T / (U * NRfull)))],
        "selected primes": per}
    # the same without the q-unit condition and without excluding q (for comparison with other conventions)
    r, d = rd(q); s, n = factors(q, r, d)
    T0 = S * s * iv.mpf([lo(1 - tail_S), 1]) - NR * n * iv.mpf([lo(1 - tail_NR), 1])
    out[str(q)]["nu(solvable, refused), no q-unit condition"] = [float(lo(T0)), float(hi(T0))]
out["seconds"] = time.time() - t0
print(json.dumps(out, indent=1))
