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
while num * 2 ** (k + 1) < den: k += 1
assert num * 2 ** k < den
print("C1 threshold T = %.3f, sqrt(T) = %.3f (float)" % (float(T), sqrt(float(T))))
print("|supp(h)| / |R_q^x| < 2^-%d  (exact integer comparison; 2^-%d not established by this bound: %s)" % (k, k + 1, not num * 2 ** (k + 1) < den))
gh = sqrt(2 * N / (2 * pi * e)) * sqrt(Q)
print("float: Gaussian-heuristic length of a random 2N-dim lattice of volume q^N = %.0f; admitted bound 3387.1; ratio %.2f" % (gh, gh / 3387.1))
sig = 1.17 * sqrt(Q / (2 * N)); ss = 2 * N * sqrt(log(8 * N * Q)) * sqrt(Q)
print("float: keygen sigma per coefficient = %.3f; Stehle-Steinfeld Thm 3 needs sigma >= 2n sqrt(ln(8nq)) q^(1/2+2eps) > %.3g (eps -> 0); short by a factor %.3g" % (sig, ss, ss / sig))
print("float: one-sided 95%% upper limit on the refusal probability from 0 of 104: %.4f" % (1 - 0.05 ** (1 / 104)))

# ---- Sharper counts (proposed by Astra 6.3 on 2026-12-13, re-derived here; IBE_BURN.md 4d) ----
# (a) Rotations.  If (f, g) is an integer pair in the ball with f a unit mod q, the 2048 pairs (x^j f, x^j g), 0 <= j < 2048
#     (x^1024 = -1), have the same norm and the same h, f stays a unit, and they are distinct (Z[x]/(x^N+1) is a domain, f != 0).
#     So the map {such pairs} -> h has fibres of size >= 2048 and |supp(h)| <= (#integer points in the ball) / 2048.
k2 = (den * 2048).bit_length() - 1 - num.bit_length()
while num * 2 ** (k2 + 1) < den * 2048: k2 += 1
assert num * 2 ** k2 < den * 2048
print("with rotations, volume count: ratio < 2^-%d (2^-%d not established: %s)" % (k2, k2 + 1, not num * 2 ** (k2 + 1) < den * 2048))
# (b) Maximum entropy.  X uniform on the M integer points with |X|^2 <= R2, U uniform on [-1/2, 1/2)^d independent.  X + U has a
#     density with differential entropy ln M, and E|X + U|^2 <= R2 + d/12.  A density on R^d with second moment S has entropy at
#     most (d/2) ln(2 pi e S / d).  Hence M <= (2 pi e (R2/d + 1/12))^(d/2).
d = 2 * N; R2 = 11471948; assert T < R2
PI = F(355, 113); E = F(27182818285, 10 ** 10)            # pi < 355/113, e < 2.7182818285
assert F(314159265359, 10 ** 11) < PI and 2.718281828459045 < float(E) and F(2718281828460, 10 ** 12) < E
base = 2 * PI * E * (F(R2, d) + F(1, 12))
num3 = base.numerator ** (d // 2); den3 = base.denominator ** (d // 2) * 2048 * (Q - 1) ** N
k3 = den3.bit_length() - 1 - num3.bit_length()
while num3 * 2 ** (k3 + 1) < den3: k3 += 1
assert num3 * 2 ** k3 < den3
print("with rotations, maximum-entropy count: ratio < 2^-%d (2^-%d not established: %s)" % (k3, k3 + 1, not num3 * 2 ** (k3 + 1) < den3))
print("float: maximum-entropy bound on log2(#integer points) = %.2f; volume bound = %.2f" % ((d // 2) * log(float(base), 2), log(num, 2) - log(7 ** 1024 * factorial(1024), 2)))
