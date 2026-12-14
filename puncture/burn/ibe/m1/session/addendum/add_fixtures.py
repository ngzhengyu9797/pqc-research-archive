#!/usr/bin/env python3
"""M1 addendum, point 6: the two different "four fixtures" in the discussion, recomputed with this session's own
arithmetic (m1common.absnorm, python-flint) from the public seeds.  Nothing is written to the archive; no key is kept.
  set A  the 12 solvable P3 refusals (extract/p4_refusals, larger q): which single shift a = +1 / -1 gives
         gcd(n(g), n(f + a g)) = 1.  Expected: 8 at +1, 4 only at -1.
  set B  Astra's 91 extra solvable refusals (astra_input/positions.json, keys filtered_<q>; stream
         default_rng([0x50434133, q, 2048]), positions one-based): the cases where the COMBINED gcd(n(g), n(f), n(f+g)) is 1
         although the SINGLE-shift gcd(n(g), n(f+g)) is not.  Expected: 4 (2 per modulus).
For the four of set B the Bezout construction is also checked here, unreduced: with a n(f) + b n(g) + c n(f+g) = 1 and
u# the adjugate (u u# = n(u)),  G = q (a f# + c h#),  F = -q (b g# + c h#),  h = f + g,  satisfy f G - g F = q exactly.
The size reduction and the residual check of Astra's bezout.py are NOT repeated here.
usage: python3 add_fixtures.py > out/add_fixtures.json"""
import sys, json, glob, time
from math import gcd
import numpy as np
from flint import fmpz_poly, fmpz
sys.path.insert(0, "..")
from m1common import absnorm, propose, common_prime_above
N = 2048
def add(f, g, a): return [x + a * y for x, y in zip(f, g)]
def modmul(a, b, n):
    p = (fmpz_poly(a) * fmpz_poly(b)).coeffs(); p += [fmpz(0)] * (2 * n - len(p))
    return [p[i] - p[i + n] for i in range(n)]
def adjnorm(f):
    """(f#, n(f)) with f f# = n(f) in Z[x]/(x^n + 1), by the tower f(x) f(-x) = E(x^2)"""
    n = len(f)
    if n == 1: return [fmpz(1)], fmpz(f[0])
    fm = [(-c if i & 1 else c) for i, c in enumerate(f)]; E = modmul(f, fm, n); assert not any(E[1::2])
    a, nrm = adjnorm(E[0::2]); up = [fmpz(0)] * n; up[0::2] = a
    return modmul(fm, up, n), nrm
def xgcd3(x, y, z):
    import gmpy2
    g1, s, t = gmpy2.gcdext(x, y); g2, u, w = gmpy2.gcdext(g1, z); assert g2 == 1
    return int(u * s), int(u * t), int(w)
def facts(f, g):
    nf, ng = absnorm(f), absnorm(g); np1, nm1 = absnorm(add(f, g, 1)), absnorm(add(f, g, -1))
    return {"gcd(n(f), n(g))": gcd(nf, ng), "gcd(n(g), n(f+g))": gcd(ng, np1), "gcd(n(g), n(f-g))": gcd(ng, nm1), "gcd(n(f), n(f+g))": gcd(nf, np1),
            "combined gcd(n(g), n(f), n(f+g))": gcd(nf, ng, np1), "combined gcd(n(g), n(f), n(f+g), n(f-g))": gcd(nf, ng, np1, nm1)}, (nf, ng, np1)
out = {}; t0 = time.time()
# ---- set A
A = []
for fn in sorted(glob.glob("../../../extract/p4_refusals/p4_refusals_q16760833_*.json")):
    recs = json.load(open(fn)); want = {r["proposal (1-based)"]: r for r in recs if r["class"] == "solvable"}
    if not want: continue
    seed = recs[0]["seed"]; rng = np.random.default_rng(seed)
    for idx in range(1, max(want) + 1):
        f, g = propose(rng, 16760833)
        if idx in want:
            r, _ = facts(f, g); odd = r["gcd(n(f), n(g))"]
            while odd % 2 == 0: odd //= 2
            assert odd == int(want[idx]["odd part of the gcd"])
            A.append({"seed": seed, "proposal": idx, **r})
first = lambda r: "+1" if r["gcd(n(g), n(f+g))"] == 1 else ("-1" if r["gcd(n(g), n(f-g))"] == 1 else "neither")
out["set A: 12 solvable P3 refusals"] = {"cases": len(A), "first single shift that works, order +1, -1": {k: sum(1 for r in A if first(r) == k) for k in ("+1", "-1", "neither")},
    "the ones needing -1": [{"seed": r["seed"], "proposal": r["proposal"], "gcd(n(g), n(f+g))": r["gcd(n(g), n(f+g))"], "combined gcd at +1": r["combined gcd(n(g), n(f), n(f+g))"]} for r in A if first(r) == "-1"],
    "records": A}
# ---- set B
pos = json.load(open("astra_input/positions.json")); B = []; four = []
for key in ("filtered_16760833", "filtered_8380417"):
    q = int(key.split("_")[1]); rng = np.random.default_rng([0x50434133, q, N]); at = 0
    for seed, i, d in pos[key]:
        assert seed is None and i > at
        while at < i: f, g = propose(rng, q); at += 1
        r, (nf, ng, nh) = facts(f, g); assert r["gcd(n(f), n(g))"] == d and nf % q and ng % q
        rec = {"q": q, "position": i, **r}; B.append(rec)
        if r["combined gcd(n(g), n(f), n(f+g))"] == 1 and r["gcd(n(g), n(f+g))"] != 1:
            ts = time.time(); h = add(f, g, 1)
            fs, n1 = adjnorm(f); gs, n2 = adjnorm(g); hs, n3 = adjnorm(h); assert (int(n1), int(n2), int(n3)) == (nf, ng, nh)
            a, b, c = xgcd3(nf, ng, nh); assert a * nf + b * ng + c * nh == 1
            G = [q * (a * x + c * z) for x, z in zip(fs, hs)]; F = [-q * (b * y + c * z) for y, z in zip(gs, hs)]
            lhs = [x - y for x, y in zip(modmul(f, G, N), modmul(g, F, N))]
            rec2 = dict(rec); rec2["no common prime ideal above the primes of the three pairwise gcds"] = not any(
                common_prime_above(f, g, p) for p in {r["gcd(n(f), n(g))"], r["gcd(n(g), n(f+g))"]})
            rec2["unreduced Bezout pair satisfies f G - g F = q exactly"] = lhs == [q] + [0] * (N - 1)
            rec2["max bits of unreduced F, G"] = max(int(abs(x)).bit_length() for x in F + G); rec2["seconds"] = time.time() - ts
            four.append(rec2)
cls = lambda r: ("single +1" if r["gcd(n(g), n(f+g))"] == 1 else "combined at +1 only" if r["combined gcd(n(g), n(f), n(f+g))"] == 1 else
                 "single -1" if r["gcd(n(g), n(f-g))"] == 1 else "combined at -1 only" if r["combined gcd(n(g), n(f), n(f+g), n(f-g))"] == 1 else "none")
out["set B: Astra's 91 extra solvable refusals"] = {"cases": len(B), "by modulus": {str(q): {k: sum(1 for r in B if r["q"] == q and cls(r) == k)
    for k in ("single +1", "combined at +1 only", "single -1", "combined at -1 only", "none")} for q in (16760833, 8380417)},
    "the four (combined gcd 1 at +1, single-shift gcd(n(g), n(f+g)) > 1)": four,
    "in all four gcd(n(f), n(f+g)) = 1": all(r["gcd(n(f), n(f+g))"] == 1 for r in four), "records": B}
out["seconds"] = time.time() - t0
print(json.dumps(out, indent=1))
