#!/usr/bin/env python3
"""Primality and splitting of the two N = 2048 feasibility moduli, by trial division (exact)."""
def factor(n):
    f = {}; p = 2
    while p * p <= n:
        while n % p == 0: f[p] = f.get(p, 0) + 1; n //= p
        p += 1
    if n > 1: f[n] = f.get(n, 0) + 1
    return f
for q in (16760833, 8380417):
    assert factor(q) == {q: 1}                      # prime
    fq = factor(q - 1); assert (q - 1) % 4096 == 0  # x^2048 + 1 splits into linear factors mod q
    g = next(g for g in range(2, q) if all(pow(g, (q - 1) // p, q) != 1 for p in fq))
    z = pow(g, (q - 1) // 4096, q); assert pow(z, 2048, q) == q - 1 and pow(z, 4096, q) == 1
    roots = {pow(z, 2 * k + 1, q) for k in range(2048)}; assert len(roots) == 2048 and all(pow(r, 2048, q) == q - 1 for r in roots)
    b = q.bit_length()
    print({"q": q, "prime": True, "q-1": fq, "(q-1)/4096": (q - 1) // 4096, "generator": g, "primitive 4096th root": z,
           "distinct roots of x^2048+1": len(roots), "bits": b, "hash acceptance q/2^bits": q / 2 ** b,
           "1-(1-1/q)^2048": 1 - (1 - 1 / q) ** 2048})
