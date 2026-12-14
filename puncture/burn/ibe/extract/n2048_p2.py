#!/usr/bin/env python3
"""N = 2048 pilot P2 loader (PILOT2_N2048.md).  Exploratory: nothing here is an adopted parameter set.
`import n2048_p2` INSTEAD OF n2048, before any other module of this directory.  n2048.py (P1) is not edited.

P2 generator = P1's keygen_bounded with the reduction at EVERY degree 2, 4, ..., 2048 of the tower replaced by one
exact step (n2048.reduce_exact):  A = F f* + G g*, D = f f* + g g*, (adj, det) with D adj = det in Z, det > 0
(n2048.adjdet: D(x) D(-x) = E(x^2), recursion on E), k = floor((2 A adj + det) / (2 det)) coefficientwise (round half
up), (F, G) <- (F, G) - k (f, g).  All products are falcon.py's integer Karatsuba (ntrugen.karamul).  No binary64
arithmetic and no pass limit is left in the solver; ReduceLimit cannot be raised.

Every exact step is re-checked from scratch (VERIFY, default on): the projection of the OUTPUT on (f, g) is recomputed
and -det <= 2 num < det is asserted coefficientwise (residual in [-1/2, 1/2)); the largest |residual| per call is kept in
RESID as (degree, float)."""
import os, n2048
from fractions import Fraction
ALL_DEGREES = tuple(1 << j for j in range(1, 12)); assert ALL_DEGREES[-1] == n2048.Nn
n2048.EXACT_DEGREES = ALL_DEGREES; n2048._nmul = n2048.karamul
VERIFY = os.environ.get("P2_VERIFY", "1") == "1"; RESID = []
_re = n2048.reduce_exact
def reduce_exact_checked(f, g, F, G):
    F2, G2 = _re(f, g, F, G)
    if VERIFY:
        num, det = n2048.projection(f, g, F2, G2); assert all(-det <= 2 * x < det for x in num), "residual outside [-1/2, 1/2) at degree %d" % len(f)
        RESID.append((len(f), float(Fraction(max(abs(x) for x in num), det))))
    return F2, G2
n2048.reduce_exact = reduce_exact_checked
