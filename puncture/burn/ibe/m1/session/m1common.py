#!/usr/bin/env python3
"""M1 session, shared helpers.  Exact arithmetic in R = Z[x]/(x^N + 1) with python-flint; nothing here touches the
generator, the solver or any archived file.  absnorm(f) = N_{K/Q}(f) = Res(f, x^N + 1), computed by the tower of
relative norms  f(x) f(-x) = e(x^2)  (the same tower the archived solver uses, ntrugen.field_norm)."""
import numpy as np
from math import sqrt, gcd
from flint import fmpz_poly, fmpz, nmod_poly
QS = (16760833, 8380417)
def sigma_fg(q, N=2048): return 1.17 * sqrt(q / (2 * N))
def propose(rng, q, N=2048):
    """one proposal exactly as n2048.keygen_bounded draws it: f first, then g"""
    s = sigma_fg(q, N)
    f = [int(x) for x in np.rint(rng.normal(0, s, N))]; g = [int(x) for x in np.rint(rng.normal(0, s, N))]
    return f, g
def absnorm(f):
    """absolute norm of f in Z[x]/(x^n + 1), n = len(f) a power of two (exact integer, sign included)"""
    n = len(f); a = fmpz_poly(list(f))
    while n > 1:
        c = a.coeffs(); c += [fmpz(0)] * (n - len(c))
        b = fmpz_poly([(-v if i & 1 else v) for i, v in enumerate(c)])
        p = (a * b).coeffs(); p += [fmpz(0)] * (2 * n - 1 - len(p))
        e = [p[2 * i] - (p[2 * i + n] if 2 * i + n < len(p) else 0) for i in range(n // 2)]   # reduce mod x^n + 1, keep even part
        assert all(p[2 * i + 1] - (p[2 * i + 1 + n] if 2 * i + 1 + n < len(p) else 0) == 0 for i in range(n // 2))
        a = fmpz_poly(e); n //= 2
    c = a.coeffs()
    return int(c[0]) if c else 0
def common_prime_above(f, g, p):
    """True iff some prime ideal of R above the rational prime p contains both f and g:
    gcd(f mod p, g mod p, x^N + 1 mod p) != 1 in F_p[x].  (R/pR = F_p[x]/(x^N+1); primes above p <-> irreducible factors.)"""
    n = len(f); m = nmod_poly([1] + [0] * (n - 1) + [1], p)
    d = m.gcd(nmod_poly([int(c) % p for c in f], p)).gcd(nmod_poly([int(c) % p for c in g], p))
    return d.degree() > 0
def is_unit_mod(f, p):
    n = len(f); m = nmod_poly([1] + [0] * (n - 1) + [1], p)
    return m.gcd(nmod_poly([int(c) % p for c in f], p)).degree() == 0
def small_factor(d, bound=10 ** 7):
    """prime factors of d below bound by trial division, and the unfactored cofactor"""
    out = []; p = 2
    while p < bound and p * p <= d:
        if d % p == 0:
            out.append(p)
            while d % p == 0: d //= p
        p += 1 if p == 2 else 2
    return out, d
