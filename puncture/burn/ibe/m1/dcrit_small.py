#!/usr/bin/env python3
"""M1 note, section 1: the shifted-norm criterion in R_n = Z[x]/(x^n + 1), n a power of two, checked against an independent
definition of coprimality.  Mine, written before seeing Astra's derivation (which did not reach me).
  truth(f, g): the ideal (f, g) is R_n  <=>  the 2n rotations x^i f, x^i g generate Z^n  <=>  gcd of the n x n minors of the
               2n x n rotation matrix is 1 (computed as the product of the invariant factors via integer row reduction).
  D_K(f, g) = gcd(n(g), n(f + k g) : k in K),  n(.) = |resultant with x^n + 1|.
Part A: exhaustive over coefficient boxes: D_{0..n-1} = 1  <=>  truth.
Part B: how often smaller shift sets ({0}, {0,1}, {0,1,-1}) agree with truth.
Part C: tightness.  For a prime p = 1 mod 2n (n primes above p) build, by CRT, g in exactly one prime above p and f with
        f + k g in a different prime for each k = 0..n-2: then D_{0..n-2} is divisible by p although (f, g) = R_n.
usage: python3 dcrit_small.py"""
import itertools, json, random
from math import gcd
from functools import reduce
def mul(a, b, n):
    c = [0] * n
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                k = i + j
                if k < n: c[k] += x * y
                else: c[k - n] -= x * y
    return c
def fnorm(a):
    """field norm to the subring in x^2: a(x) a(-x), as a polynomial of half length"""
    n = len(a); e, o = a[0::2], a[1::2]; h = n // 2; ee = mul(e, e, h); oo = mul(o, o, h)
    return [ee[i] - (oo[i - 1] if i else -oo[h - 1]) for i in range(h)]          # e(y)^2 - y o(y)^2, y = x^2, y^h = -1
def absnorm(a):
    while len(a) > 1: a = fnorm(a)
    return abs(a[0])
def D(f, g, K): return reduce(gcd, [absnorm(g)] + [absnorm([x + k * y for x, y in zip(f, g)]) for k in K])
def rot(a, i, n): return [(-1 if j < i else 1) * a[(j - i) % n] for j in range(n)]
def truth(f, g):
    """index of the lattice spanned by all rotations of f and g in Z^n equals 1 (0 rows -> False)"""
    n = len(f); M = [rot(f, i, n) for i in range(n)] + [rot(g, i, n) for i in range(n)]; det = 1
    for c in range(n):
        while True:
            rows = [r for r in range(c, len(M)) if M[r][c]]
            if not rows: return False
            p = min(rows, key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]; done = True
            for r in range(c + 1, len(M)):
                if M[r][c]:
                    q = M[r][c] // M[c][c]; M[r] = [x - q * y for x, y in zip(M[r], M[c])]
                    if M[r][c]: done = False
            if done: break
        det *= abs(M[c][c])
        if det != 1: return False
    return True
res = {}
# ---- A, B ----
for n, box in ((2, range(-6, 7)), (4, range(-2, 3)), (8, None)):
    if box is not None: pairs = [(list(f), list(g)) for f in itertools.product(box, repeat=n) for g in itertools.product(box, repeat=n)]
    else:
        rnd = random.Random(20261214); pairs = [([rnd.randint(-3, 3) for _ in range(n)], [rnd.randint(-3, 3) for _ in range(n)]) for _ in range(20000)]
    full = list(range(n)); cnt = {"pairs": len(pairs), "coprime": 0, "D_{0..n-1} = 1 <=> coprime: mismatches": 0}
    sets = {"{0}": [0], "{0,1}": [0, 1], "{0,1,-1}": [0, 1, -1]}; miss = {k: 0 for k in sets}; wrong = {k: 0 for k in sets}
    for f, g in pairs:
        t = truth(f, g); cnt["coprime"] += t; cnt["D_{0..n-1} = 1 <=> coprime: mismatches"] += (D(f, g, full) == 1) != t
        for k, K in sets.items():
            d = D(f, g, K) == 1; miss[k] += t and not d; wrong[k] += d and not t
    cnt["coprime pairs with D_K > 1, by K"] = miss; cnt["non-coprime pairs with D_K = 1, by K (must be 0)"] = wrong
    res["n = %d, %s" % (n, "coefficients in [%d, %d], exhaustive" % (box[0], box[-1]) if box else "20000 random pairs, coefficients in [-3, 3]")] = cnt
# ---- C ----
def tight(n, p):
    w = next(pow(x, (p - 1) // (2 * n), p) for x in range(2, p) if pow(pow(x, (p - 1) // (2 * n), p), n, p) == p - 1)
    roots = [pow(w, 2 * i + 1, p) for i in range(n)]                      # the n primes above p: evaluation at each root
    def interp(vals):
        out = []
        for k in range(n): out.append(sum(v * pow(r, -k, p) for v, r in zip(vals, roots)) * pow(n, -1, p) % p)
        return [x - p if x > p // 2 else x for x in out]
    gv = [0] + [1] * (n - 1); fv = [1] + [(-k) % p for k in range(n - 1)]  # g vanishes only at root 0; f + k g vanishes at root k + 1
    g = interp(gv); f = interp(fv); assert all(sum(c * pow(r, i, p) for i, c in enumerate(g)) % p == v for r, v in zip(roots, gv))
    while not truth(f, g): f[0] += p                                      # same residues mod p; removes an accidental common prime elsewhere
    return {"f": f, "g": g, "coprime (lattice index 1)": truth(f, g), "D_{0..n-2} mod p": D(f, g, range(n - 1)) % p, "D_{0..n-1}": D(f, g, range(n))}
res["tightness, n = 4, p = 17"] = tight(4, 17); res["tightness, n = 8, p = 17"] = tight(8, 17); res["tightness, n = 16, p = 97"] = tight(16, 97)
json.dump(res, open("dcrit_small.json", "w"), indent=1); print(json.dumps(res, indent=1))
