#!/usr/bin/env python3
"""M1 addendum, point 4: the global step missing from frozen A.4.
Frozen A.4 prescribes residues of f, g at the N roots of x^N + 1 modulo a split prime p and says "(f, g) = R".  Residues
mod p only give: no common prime ideal ABOVE p.  This script shows on the same residues that
  (1) some lifts are not coprime (a common prime above another rational prime), so the residues alone do not prove (f, g) = R;
      at N = 2048, p = 12289 an explicit lift with f(1), g(1) both even is exhibited (common prime above 2);
  (2) a coprime lift exists in every case tried, as the CRT argument of ADDENDUM.md section 4 guarantees, also for
      arbitrary shift lists of length <= N - 1 (finite check at n = 8, 16; search over lifts, not the CRT construction itself).
The frozen N = 2048 example (../out/crit_tight_2048.json) is not recomputed here; (f, g) = R there was checked directly
by gcd(n(g), n(f + 2047 g)) = 1.
usage: python3 add_crt.py > out/add_crt.json"""
import sys, json
from math import gcd
import numpy as np
sys.path.insert(0, "..")
from m1common import absnorm, common_prime_above
def roots_of_minus_one(n, p):
    assert (p - 1) % (2 * n) == 0
    for h in range(2, p):
        w = pow(h, (p - 1) // (2 * n), p)
        if pow(w, n, p) == p - 1: return [pow(w, 2 * i + 1, p) for i in range(n)]
def interpolate(vals, roots, p):
    n = len(roots); ninv = pow(n, -1, p); out = []
    for j in range(n):
        s = sum(v * pow(r, -j, p) for v, r in zip(vals, roots)) % p * ninv % p
        out.append(s - p if s > p // 2 else s)
    return out
def D_of(f, g, shifts):
    D = absnorm(g)
    for a in shifts: D = gcd(D, absnorm([x + a * y for x, y in zip(f, g)]))
    return abs(D)
def coprime(f, g): return D_of(f, g, range(len(f))) == 1          # frozen A.3: D = 1 <=> (f, g) = R
out = {}; rng = np.random.default_rng(2026121490)
for n, p, lists in ((8, 17, [list(range(7)), [-3, -2, -1, 0, 1, 2, 3], [5, 40, -9, 100, 3]]), (16, 97, [list(range(15)), list(range(-7, 8)), [1000, -1, 7, 96, 98]])):
    roots = roots_of_minus_one(n, p); res = []
    for sh in lists:
        assert len(sh) <= n - 1
        # g = 0 at root 0, 1 elsewhere; f = 1 at root 0, -a_i at root i (1 at the roots left over)
        g0 = interpolate([0] + [1] * (n - 1), roots, p); f0 = interpolate([1] + [(-a) % p for a in sh] + [1] * (n - 1 - len(sh)), roots, p)
        bad = good = 0; ex_bad = ex_good = None
        for t in range(400):
            s = rng.integers(-2, 3, n); u = rng.integers(-2, 3, n)
            f = [int(x + p * y) for x, y in zip(f0, s)]; g = [int(x + p * y) for x, y in zip(g0, u)]
            if not any(g): continue
            Dsh = D_of(f, g, sh); assert Dsh % p == 0                # p divides n(g) and every n(f + a g), whatever the lift
            assert not common_prime_above(f, g, p)                   # the local statement always holds
            if coprime(f, g):
                good += 1; ex_good = ex_good or {"f": f, "g": g, "gcd over n(g) and the listed shifts": Dsh}
            else:
                bad += 1; ex_bad = ex_bad or {"f": f, "g": g, "f(1), g(1)": [sum(f), sum(g)], "full n-shift D": D_of(f, g, range(n))}
        res.append({"shifts": sh, "lifts tried": good + bad, "lifts with (f, g) = R": good, "lifts with (f, g) != R": bad, "example not coprime": ex_bad, "example coprime": ex_good})
    out["n = %d, p = %d" % (n, p)] = res
# N = 2048, p = 12289: same residues as the frozen example, a lift that is not coprime
n, p = 2048, 12289; roots = roots_of_minus_one(n, p)
g = interpolate([0] + [1] * (n - 1), roots, p); f = interpolate([1] + [(-(i - 1)) % p for i in range(1, n)], roots, p)
r = {"centred lift: f(1), g(1) parities": [sum(f) % 2, sum(g) % 2]}
f2 = list(f); g2 = list(g)
if sum(f2) % 2: f2[1] += p
if sum(g2) % 2: g2[1] += p
r.update({"modified lift: added p*x to": [f2 != f, g2 != g], "modified lift: f(1), g(1) parities": [sum(f2) % 2, sum(g2) % 2],
          "modified lift: common prime above 2": common_prime_above(f2, g2, 2), "modified lift: common prime above 12289": common_prime_above(f2, g2, p),
          "modified lift: 2 | gcd(n(f), n(g))": gcd(absnorm(f2), absnorm(g2)) % 2 == 0,
          "same residues mod p": all((a - b) % p == 0 for a, b in zip(f + g, f2 + g2))})
out["N = 2048, p = 12289"] = r
print(json.dumps(out, indent=1))
