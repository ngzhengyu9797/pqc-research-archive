#!/usr/bin/env python3
"""Smallest BKZ block size beta meeting the 2016 estimate  sigma sqrt(beta) <= delta(beta)^(2 beta - d - 1) q^((d-n)/d)  for the
NTRU key (f, g), sigma = 1.17 sqrt(q / 2n), lattice dimension n < d <= 2n (volume q^(d-n)).  Hand evaluation of the standard
condition, NOT estimator output; N = 1024 is the comparison with the estimator's 975."""
from math import pi, e, sqrt, log, exp
delta = lambda b: (b / (2 * pi * e) * (pi * b) ** (1 / b)) ** (1 / (2 * (b - 1)))
for n, q in ((1024, 8380417), (2048, 16760833), (2048, 8380417)):
    sg = 1.17 * sqrt(q / (2 * n)); best = None
    for d in range(n + 50, 2 * n + 1):
        for b in range(60, d):
            if log(sg) + 0.5 * log(b) <= (2 * b - d - 1) * log(delta(b)) + ((d - n) / d) * log(q):
                if best is None or b < best[0]: best = (b, d)
                break
    print({"n": n, "q": q, "sigma": round(sg, 2), "beta": best[0], "d": best[1], "0.292 beta": round(0.292 * best[0], 1), "0.265 beta": round(0.265 * best[0], 1)})
