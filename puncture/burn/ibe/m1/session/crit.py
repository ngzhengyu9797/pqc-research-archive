#!/usr/bin/env python3
"""M1 part A: the shifted-norm gcd  D = gcd(n(g), n(f), n(f+g), ..., n(f+(N-1)g))  against two independent tests.
  (i)  second method, small degree: (f, g) = R  iff  the Z-lattice spanned by the 2n columns x^i f, x^i g has index 1
       in Z^n (Hermite normal form = identity);  q in (f, g)  iff  q e_0 is in that lattice (HNF back-substitution).
  (ii) direct common-root check: a prime ideal above p contains f and g  iff  gcd(f, g, x^n + 1) != 1 in F_p[x].
modes
  small  n q trials seed    random small-coefficient pairs at degree n: D = 1 vs (i), solvability vs (i), incl. non-q-units
  tight  n p                 pair with (f, g) = R whose running gcd over g and the shifts 0..n-2 is still divisible by p
  p4     jsonfile...         replay P3 streams for the refusals recorded in extract/p4_refusals/*.json (q = 16760833)"""
import sys, json, os, re, time
import numpy as np
from math import gcd
from flint import fmpz_mat, nmod_poly
from m1common import absnorm, common_prime_above, propose, is_unit_mod
def lattice_hnf(f, g):
    n = len(f); rows = []
    for v in (f, g):
        c = list(v)
        for _ in range(n):
            rows.append(c); c = [-c[-1]] + c[:-1]        # multiply by x mod x^n + 1
    return fmpz_mat(rows).hnf()                           # row HNF of a 2n x n matrix
def ideal_is_unit(H, n): return all(int(H[i, j]) == (1 if i == j else 0) for i in range(n) for j in range(n))
def contains_scalar(H, n, q):
    """q e_0 in the row lattice of the (upper triangular, full rank) HNF H?"""
    v = [q] + [0] * (n - 1)
    for i in range(n):
        d = int(H[i, i])
        if d == 0: return None
        if v[i] % d: return False
        k = v[i] // d
        v = [a - k * int(H[i, j]) for j, a in enumerate(v)]
    return not any(v)
def running(f, g, shifts):
    """running gcd over n(g), n(f + a g) for a in shifts; returns (D, number of shifts used when it first hit 1 or None)"""
    D = absnorm(g)
    for k, a in enumerate(shifts):
        if D in (1, -1): return 1, k
        D = gcd(D, absnorm([x + a * y for x, y in zip(f, g)]))
    return abs(D), (len(shifts) if abs(D) == 1 else None)
def roots_of_minus_one(n, p):
    assert (p - 1) % (2 * n) == 0
    for h in range(2, p):
        w = pow(h, (p - 1) // (2 * n), p)
        if pow(w, n, p) == p - 1: return [pow(w, 2 * i + 1, p) for i in range(n)]
def interpolate(vals, roots, p):
    """coefficients (centred mod p) of the polynomial of degree < n with f(roots[i]) = vals[i]: inverse negacyclic NTT"""
    n = len(roots); ninv = pow(n, -1, p); out = []
    for j in range(n):
        s = sum(v * pow(r, -j, p) for v, r in zip(vals, roots)) % p * ninv % p
        out.append(s - p if s > p // 2 else s)
    return out
mode = sys.argv[1]
if mode == "small":
    n, q, trials, seed = map(int, sys.argv[2:6]); rng = np.random.default_rng(seed)
    c = {"trials": trials, "D=1": 0, "(f,g)=R": 0, "D=1 <=> (f,g)=R violated": 0, "solvable": 0, "both q-units": 0,
         "q-units: D=1 <=> solvable violated": 0, "not both q-units: solvable with D != 1": 0, "scalar gcd(n(f),n(g)) != 1 with (f,g)=R": 0,
         "max shifts used when D = 1": 0}
    for t in range(trials):
        w = (1, 2, 4, q)[t % 4]                      # mix of widths; width q makes non-q-units and ideals above q common
        f = [int(x) for x in rng.integers(-w, w + 1, n)]; g = [int(x) for x in rng.integers(-w, w + 1, n)]
        if t % 16 == 15:                             # force a common prime above q: multiply both by a non-unit of norm q-ish
            r = roots_of_minus_one(n, q)[0]; lin = [-r, 1] + [0] * (n - 2)
            from flint import fmpz_poly
            def mul(a, b):
                pr = (fmpz_poly(a) * fmpz_poly(b)).coeffs(); pr += [0] * (2 * n - len(pr))
                return [int(pr[i]) - int(pr[i + n]) for i in range(n)]
            f, g = mul(f, lin), mul(g, lin)
        if not any(f) or not any(g): continue
        H = lattice_hnf(f, g); unit = ideal_is_unit(H, n); solv = contains_scalar(H, n, q)
        D, used = running(f, g, range(n)); units = is_unit_mod(f, q) and is_unit_mod(g, q)
        c["D=1"] += D == 1; c["(f,g)=R"] += unit; c["solvable"] += bool(solv); c["both q-units"] += units
        c["D=1 <=> (f,g)=R violated"] += (D == 1) != unit
        if units: c["q-units: D=1 <=> solvable violated"] += (D == 1) != bool(solv)
        elif solv and D != 1: c["not both q-units: solvable with D != 1"] += 1
        if unit and gcd(absnorm(f), absnorm(g)) != 1: c["scalar gcd(n(f),n(g)) != 1 with (f,g)=R"] += 1
        if used: c["max shifts used when D = 1"] = max(c["max shifts used when D = 1"], used)
    print(json.dumps({"n": n, "q": q, "seed": seed, **c}, indent=1))
elif mode == "tight":
    n, p = int(sys.argv[2]), int(sys.argv[3]); roots = roots_of_minus_one(n, p)
    # g = 0 at root 0 and 1 elsewhere; f = 1 at root 0 and -(i-1) at root i >= 1: f + a g vanishes at root a+1 for a = 0..n-2
    g = interpolate([0] + [1] * (n - 1), roots, p); f = interpolate([1] + [(-(i - 1)) % p for i in range(1, n)], roots, p)
    out = {"n": n, "p": p}
    for bump in range(50):                           # f -> f + bump * p * x keeps every residue mod p
        f2 = list(f); f2[1] += bump * p
        ng = absnorm(g); last = gcd(ng, absnorm([x + (n - 1) * y for x, y in zip(f2, g)]))
        if last == 1:
            D = ng; hist = []
            for a in range(n - 1):
                D = gcd(D, absnorm([x + a * y for x, y in zip(f2, g)]))
            out.update({"bump": bump, "gcd(n(g), n(f+(n-1)g))": 1, "(f,g) = R": True,
                        "running gcd over g and shifts 0..n-2": str(D) if D.bit_length() < 200 else "%d bits" % D.bit_length(),
                        "p divides it": D % p == 0, "it is a power of p": (lambda d: (lambda e: d == p ** e)(round(np.log(d) / np.log(p))) if d.bit_length() < 900 else None)(D),
                        "max |coefficient| of f, g": [max(map(abs, f2)), max(map(abs, g))]})
            if n <= 64: out["(f,g) = R by HNF"] = ideal_is_unit(lattice_hnf(f2, g), n)
            break
    print(json.dumps(out, indent=1))
elif mode == "p4":
    Q = 16760833; N = 2048; res = []; t0 = time.time()
    for fn in sys.argv[2:]:
        recs = json.load(open(fn)); seed = recs[0]["seed"]; want = {r["proposal (1-based)"]: r for r in recs}
        rng = np.random.default_rng(seed)
        for idx in range(1, max(want) + 1):
            f, g = propose(rng, Q)
            if idx not in want: continue
            r = want[idx]; nf, ng = absnorm(f), absnorm(g); d = gcd(nf, ng)
            odd = d
            while odd % 2 == 0: odd //= 2
            assert odd == int(r["odd part of the gcd"]) and [sum(f) % 2, sum(g) % 2] == r["f(1), g(1) parity"]   # same proposal as P4
            D, used = running(f, g, range(N))
            from exp_gs import odd_primes_of
            ps, rest = odd_primes_of(d)
            res.append({"seed": seed, "proposal": idx, "P4 class": r["class"], "D == 1": D == 1, "shifts used": used,
                        "D if not 1": (str(D) if D != 1 else None), "odd primes of gcd(n(f), n(g))": ps, "unresolved": rest != 1,
                        "common prime above 2": common_prime_above(f, g, 2),
                        "common prime above an odd prime of the gcd": [p for p in ps if common_prime_above(f, g, p)]})
    agree = sum((r["P4 class"] == "solvable") == r["D == 1"] for r in res)
    json.dump({"refusals": len(res), "criterion agrees with P4 class": agree, "seconds": time.time() - t0, "records": res}, sys.stdout, indent=1)
