#!/usr/bin/env python3
"""Support-size bound for public keys admitted by the N = 2048 pilot generator (PILOT_N2048.md; extension proposed by
Astra 6.3 on 2026-12-14, re-derived here).  Same argument as support_count.py (b): maximum-entropy count of the integer
points with |(f, g)|^2 <= T, T = fl(1.17^2 q) (the keygen norm test; C1 is stricter), divided by the 2N signed rotations
and by |R_q^x| = (q - 1)^N (x^N + 1 splits completely).  Exact rational arithmetic; floats are informational."""
from fractions import Fraction as F
from math import log, isqrt
N = 2048; d = 2 * N
PI = F(355, 113); E = F(27182818285, 10 ** 10)
assert F(314159265359, 10 ** 11) < PI and F(2718281828460, 10 ** 12) < E      # pi < 3.14159265359 < 355/113, e < 2.71828182846 < E
def strongest(num, den):
    k = den.bit_length() - 1 - num.bit_length()
    while num * 2 ** (k + 1) < den: k += 1
    assert num * 2 ** k < den and not num * 2 ** (k + 1) < den
    return k
for Q in (16760833, 8380417):
    assert (Q - 1) % (2 * N) == 0
    T = F((1.17 ** 2) * Q); R2 = T.numerator // T.denominator + 1; assert T < R2      # gs_norm >= |(f, g)|^2, so admitted pairs have |(f, g)|^2 <= T
    base = 2 * PI * E * (F(R2, d) + F(1, 12))                                          # M <= base^(d/2)
    num = base.numerator ** (d // 2); den = base.denominator ** (d // 2) * (Q - 1) ** N
    k1 = strongest(num, den); k2 = strongest(num, den * 2 * N)
    print("q = %d: |(f, g)|^2 <= %d; log2(#points) <= %.2f (float); ratio < 2^-%d without rotations, < 2^-%d with the %d rotations (next exponent not established)"
          % (Q, R2, (d // 2) * log(float(base), 2), k1, k2, 2 * N))
