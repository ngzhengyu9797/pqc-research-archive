#!/usr/bin/env python3
"""M1 part A/B: in the independent-residue model nu (model.py), the mass of
   {f, g q-units, (f, g) = R, and gcd(n(f + a g), n(g)) != 1 for every a in A}     A a fixed finite shift set containing 0,
i.e. the proposals that a solver trying the pairs (f + a g, g), a in A, still refuses although the equation is solvable.
Per prime ideal of norm Q (r of them above p) the residue pair (f, g) is uniform on F_Q^2; with t = -f/g where g != 0:
   P_p(S) = nu(no common prime above p, and not [g in some prime above p and t_j in S for some j])
          = d0^r + cS^r - dS^r,   d0 = 1 - 1/Q,  cS = (Q-1)/Q^2 + (Q-1)/Q (1 - s/Q),  dS = (Q-1)/Q (1 - s/Q),  s = #(S mod p)
   nu(solvable, all a in A refused) = sum_{S subset A} (-1)^|S| prod_p P_p(S)        (P_p(empty) = (1 - Q^-2)^r)
Primes: all below 10^5 and the completely split ones below 10^9 (truncation; the tails are enclosed in model.py for the
case A = {0} and are smaller here).  mpmath, 60 digits; these are MODEL values, not theorems about the generator."""
import json, itertools, gmpy2
from mpmath import mp, mpf
mp.dps = 60; N = 2048
def rd(p):
    d = 1; x = p % (2 * N)
    while x != 1: x = x * x % (2 * N); d *= 2
    return N // d, d
primes = [2] + [p for p in range(3, 10 ** 5) if gmpy2.is_prime(p) and p % 4096 != 1] + [p for p in range(4097, 10 ** 9, 4096) if gmpy2.is_prime(p)]
def P(p, S):
    if p == 2:
        return mpf(3) / 4                              # one prime, F_2: common zero has mass 1/4; g = 0 forces f != 0, f + a g != 0
    r, d = rd(p)
    if d > 16: return mpf(1)                           # Q >= 3^32
    Q = mpf(p) ** d; s = len({a % p for a in S})
    d0 = 1 - 1 / Q; cS = (Q - 1) / Q ** 2 + (Q - 1) / Q * (1 - s / Q); dS = (Q - 1) / Q * (1 - s / Q)
    return d0 ** r + cS ** r - dS ** r if S else (1 - 1 / Q ** 2) ** r
out = {}
SETS = [[0], [0, 1], [0, 1, -1], [0, 1, -1, 2], [0, 1, -1, 2, -2], [0, 1, -1, 2, -2, 3, -3], [0, 1, -1, 2, -2, 3, -3, 4, -4]]
for q in (16760833, 8380417):
    U = (1 - mpf(1) / q) ** (2 * N); res = {}
    for A in SETS:
        tot = mpf(0)
        for k in range(len(A) + 1):
            for S in itertools.combinations(A, k):
                pr = mpf(1)
                for p in primes:
                    if p != q: pr *= P(p, S)
                tot += (-1) ** k * pr
        solv = mpf(1)
        for p in primes:
            if p != q: solv *= P(p, ())
        res[str(A)] = {"nu(q-units, solvable, every shift refused)": float(U * tot), "given q-units and solvable": float(tot / solv)}
    out[q] = res
print(json.dumps(out, indent=1))
