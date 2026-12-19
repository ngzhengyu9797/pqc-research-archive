#!/usr/bin/env python3
"""M1 parts B/C experiment: matched pre-/post-filter classification of generator proposals.

PREDECLARED (written before any run of this script; see FROZEN_DERIVATION.md section C.3):
  per modulus q in {16760833, 8380417}: 8 streams, seeds 2026121400 + 100*k + i (k = 0 for the first q, 1 for the
  second, i = 0..7); each stream draws proposals exactly as n2048.keygen_bounded does (default_rng(seed); f then g;
  rint of normal(0, 1.17 sqrt(q/4096))) and stops at its 5000th norm pass.  40000 norm passes per q.  Moduli are never
  pooled.  Every proposal is classified, whether or not it passes the norm test, and every outcome is kept.
Per proposal, one record  [code, margin]:
  code bits: 1 norm pass | 2 f(1) even | 4 g(1) even | 8 f not a q-unit | 16 g not a q-unit | 32 gcd(n(f), n(g)) != 1 (solver refuses)
             | 64 (f, g) != R at an odd prime (common prime ideal found) | 128 gcd has a factor this script could not resolve
  margin = gs_norm / (1.17^2 q)   (float64, FFT reimplementation of ntrugen.gs_norm; check_gs.py compares the two)
For refused proposals with no common prime ideal (the event T when both are q-units) the record also carries the odd
primes of the gcd and, for a in SHIFTS, whether gcd(n(f + a g), n(g)) = 1.
usage: python3 exp_gs.py q seed passes outfile"""
import sys, json, gzip, time
import numpy as np, gmpy2
from math import gcd
from m1common import propose, absnorm, common_prime_above
N = 2048; SHIFTS = (1, -1, 2, -2, 3, -3, 4, -4)
TW = np.exp(1j * np.pi * np.arange(N) / N)
def gs_ratio(f, g, q):
    a = np.fft.fft(np.array(f, dtype=np.float64) * TW); b = np.fft.fft(np.array(g, dtype=np.float64) * TW)
    den = a.real ** 2 + a.imag ** 2 + b.real ** 2 + b.imag ** 2
    s1 = float(sum(x * x for x in f) + sum(x * x for x in g)); s2 = q * q * float(np.sum(1.0 / den)) / N
    return max(s1, s2) / ((1.17 ** 2) * q)
SPLIT = None
def odd_primes_of(d):
    """prime factors of the odd part of d: completely split primes below 10^8 by trial, then a primality test of the cofactor"""
    global SPLIT
    if SPLIT is None: SPLIT = [p for p in range(4097, 10 ** 8, 4096) if gmpy2.is_prime(p)]
    while d % 2 == 0: d //= 2
    ps = []
    for p in SPLIT:
        if d == 1: break
        if d % p == 0:
            ps.append(p)
            while d % p == 0: d //= p
    for p in range(3, 20000, 2):
        if d == 1: break
        if d % p == 0:
            ps.append(p)
            while d % p == 0: d //= p
    if d > 1 and gmpy2.is_prime(d): ps.append(int(d)); d = 1
    return ps, d
if __name__ == "__main__":
    q, seed, passes, outfile = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    rng = np.random.default_rng(seed); done = 0; recs = []; t0 = time.time()
    while done < passes:
        f, g = propose(rng, q); m = gs_ratio(f, g, q); code = 0
        if m <= 1.0: code |= 1; done += 1
        if sum(f) % 2 == 0: code |= 2
        if sum(g) % 2 == 0: code |= 4
        nf, ng = absnorm(f), absnorm(g)
        if nf % q == 0: code |= 8
        if ng % q == 0: code |= 16
        d = gcd(nf, ng); rec = [code, m]
        if d != 1:
            code |= 32; ps, rest = odd_primes_of(d)
            if rest != 1: code |= 128
            common = [p for p in ps if common_prime_above(f, g, p)]
            if common: code |= 64
            rec = [code, m, {"odd primes of gcd": ps, "common": common, "gcd even": d % 2 == 0, "unresolved bits": rest.bit_length() if rest != 1 else 0}]
            if not common and d % 2 == 1 and rest == 1:
                rec[2]["shift ok"] = {str(a): gcd(absnorm([x + a * y for x, y in zip(f, g)]), ng) == 1 for a in SHIFTS}
                rec[2]["swap ok"] = {str(a): gcd(absnorm([y + a * x for x, y in zip(f, g)]), nf) == 1 for a in SHIFTS}
        recs.append(rec)
    json.dump({"q": q, "seed": seed, "norm passes": passes, "proposals": len(recs), "seconds": time.time() - t0, "records": recs},
              gzip.open(outfile, "wt"))
