#!/usr/bin/env python3
"""Support-size bound for the admitted public keys (IBE_BURN.md 4d, Part A; observation by Astra 6.3, re-derived here).
Exact integer / rational arithmetic except the lines marked float (informational)."""
from fractions import Fraction as F
from math import factorial, sqrt, pi, e, log
N, Q = 1024, 8380417
T = F((1.17 ** 2) * Q) * (1 - F(1, 2 ** 21))      # C1 threshold of tree_cert.py: the binary64 value of 1.17^2 q, times (1 - 2^-21), as a rational
assert T < F(33871, 10) ** 2                       # every admitted key has ||(f, g)||_2 < 3387.1
assert 512 * 10000 < 2263 ** 2                     # sqrt(2048) / 2 = sqrt(512) < 22.63
assert F(33871, 10) + F(2263, 100) < 3410          # unit cubes centred on the integer points lie in the ball of radius 3410
# number of integer points <= vol(ball of radius 3410 in R^2048) = pi^1024 3410^2048 / 1024!  <  (22/7)^1024 3410^2048 / 1024!
num = 22 ** 1024 * 3410 ** 2048; den = 7 ** 1024 * factorial(1024) * (Q - 1) ** 1024      # ratio to |R_q^x| = (q-1)^1024
k = den.bit_length() - 1 - num.bit_length()
assert num * 2 ** k < den
print("C1 threshold T = %.3f, sqrt(T) = %.3f (float)" % (float(T), sqrt(float(T))))
print("|supp(h)| / |R_q^x| < 2^-%d  (exact integer comparison; 2^-%d not established by this bound: %s)" % (k, k + 1, not num * 2 ** (k + 1) < den))
gh = sqrt(2 * N / (2 * pi * e)) * sqrt(Q)
print("float: Gaussian-heuristic length of a random 2N-dim lattice of volume q^N = %.0f; admitted bound 3387.1; ratio %.2f" % (gh, gh / 3387.1))
sig = 1.17 * sqrt(Q / (2 * N)); ss = 2 * N * sqrt(log(8 * N * Q)) * sqrt(Q)
print("float: keygen sigma per coefficient = %.3f; Stehle-Steinfeld Thm 3 needs sigma >= 2n sqrt(ln(8nq)) q^(1/2+2eps) > %.3g (eps -> 0); short by a factor %.3g" % (sig, ss, ss / sig))
print("float: one-sided 95%% upper limit on the refusal probability from 0 of 104: %.4f" % (1 - 0.05 ** (1 / 104)))
