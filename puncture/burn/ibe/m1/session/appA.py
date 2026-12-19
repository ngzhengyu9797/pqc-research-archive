#!/usr/bin/env python3
"""Appendix A.1 (Corollary `cor:short`) of the ERH manuscript specialised to L = Q(zeta_4096), F = Q,
C = {1} (p = 1 mod 4096, the completely split primes), against exact counts.  Finite computation; nothing here
proves or uses ERH.  usage: python3 appA.py > out/appA.json"""
import json
from math import log, sqrt, isqrt
N, M, B = 2048, 4096, 10**9
def sieve():
    K = (B - 1) // M; flags = bytearray([1]) * (K + 1); flags[0] = 0; h = isqrt(B); small = bytearray([1]) * (h + 1)
    for p in range(2, h + 1):
        if not small[p]: continue
        small[p * p::p] = bytearray(len(small[p * p::p]))
        if p == 2: continue
        k = -pow(M, -1, p) % p
        if 1 + M * k == p: k += p
        flags[k::p] = bytearray(len(flags[k::p]))
    return [1 + M * k for k in range(1, K + 1) if flags[k]]
P = sieve(); assert len(P) == 24732
import bisect
def cnt(a, b): return bisect.bisect_right(P, b) - bisect.bisect_right(P, a)      # primes in (a, b]
out = {"field": {"degree n_L": N, "log2 |disc|": N * 11, "H_L = log(2 D_L)": (N * 11 + 1) * log(2),
                 "delta_C": "1/2048", "class": "identity: p = 1 mod 4096, residue degree 1, coprime to disc (p odd)"},
       "split primes <= 1e9": len(P)}
H = out["field"]["H_L = log(2 D_L)"]
out["threshold h = x: x >= c^2 H^2"] = {"H^2": H * H, "c needed at q": {str(q): sqrt(q) / H for q in (16760833, 8380417)},
                                       "c needed at 1e9": sqrt(1e9) / H}
rows = []
for x in (8380417, 16760833, 10**8, 5 * 10**8):
    obs = cnt(x, 2 * x - 1) if 2 * x - 1 <= B else None
    # hard-cutoff heuristic main term: integral of dt/log t over (x, 2x), over 2048
    main = sum((x / 1000) / log(x + (i + .5) * x / 1000) for i in range(1000)) / N
    # weighted sum of the corollary with the hat w(v) = 4 min(v, 1-v) (integral 1, not smooth: illustration only)
    wsum = N * sum(4 * min((p - x) / x, 1 - (p - x) / x) * log(p) for p in P if x < p < 2 * x) if 2 * x <= B else None
    rows.append({"x": x, "primes = 1 mod 4096 in (x, 2x)": obs, "li-type main term / 2048": main,
                 "(1/delta) sum w((p-x)/x) log p": wsum, "main term eta x": x,
                 "relative deviation of weighted sum": None if wsum is None else wsum / x - 1,
                 "sqrt(x) * H_L (error scale with implied constant 1)": sqrt(x) * H,
                 "error scale / main term": sqrt(x) * H / x})
out["h = x"] = rows
# short intervals at q: least h with a split prime in (q, q + h), and the corollary's requirement with c = 1
sh = []
for q in (8380417, 16760833):
    i = bisect.bisect_right(P, q); nxt = P[i]; prv = P[i - 2] if P[i - 1] == q else P[i - 1]
    need = None
    for e in range(1, 400):
        h = q * 2 ** (-e / 8)
        if h < sqrt(q) * (H + N * log(q / h)): break
    sh.append({"q": q, "q is in the list": q in P, "next split prime": nxt, "gap up": nxt - q, "previous": prv, "gap down": q - prv,
               "mean gap 2048 log q": N * log(q),
               "corollary with c = 1 needs h >= sqrt(q)(H + n log(q/h)); at h = q the right side is": sqrt(q) * H})
out["at the moduli"] = sh
# what the split-prime count controls in the refusal model: tail sum_{p > B} N^2/p^2 versus exact partial sums
tail_exact = [(Y, sum(N * N / p / p for p in P if p > Y)) for Y in (10**5, 10**6, 10**7, 10**8)]
out["sum over listed split p > Y of N^2/p^2"] = {str(Y): v for Y, v in tail_exact}
out["elementary bound for p > 1e9 (all k)"] = N * N / (M * M * ((B - 1) // M))
out["Brun-Titchmarsh-size bound for p > 1e9: integral 2 dt / (2048 log(t/4096) t^2) N^2"] = 2 * N / (B * log(B / M))
out["PNT-size value for p > 1e9: N^2/(2048 B log B)"] = N / (B * log(B))
print(json.dumps(out, indent=1))
