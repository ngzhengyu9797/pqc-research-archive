#!/usr/bin/env python3
"""Part 2: the rep = 4 'minimum summed distance' rule for odd q.  d0(w) = min(w, q-w) (circular distance to 0),
d1(w) = circular distance to M = (q+1)/2.  Claim checked: with L = #{t : w_t <= (q-1)/2},
  sum d1 < sum d0  <=>  sum y > q - 1 + L/2      (y_t = d0(w_t)),
so no single threshold on sum y implements the rule; 'q + 1' is the tie-to-1 threshold only when L in {3, 4}."""
import random
Q = 8380417; M = (Q + 1) // 2
def d0(w): return min(w, Q - w)
def d1(w): x = abs(w - M); return min(x, Q - x)
random.seed(1); bad = 0; n = 0
def check(ws):
    global bad, n
    y = sum(d0(w) for w in ws); L = sum(1 for w in ws if w <= (Q - 1) // 2)
    s0, s1 = y, sum(d1(w) for w in ws); n += 1
    assert s1 == 2 * (Q - 1) + L - y
    if (s1 < s0) != (2 * y > 2 * (Q - 1) + L): bad += 1
    return L, y, s0, s1
for _ in range(200000): check([random.randrange(Q) for _ in range(4)])
# boundary cases: sum y in [q-3, q+3] for every L
seen = {}
for L in range(5):
    for tot in range(Q - 3, Q + 4):
        for _ in range(200):
            ys = [random.randrange(0, (Q - 1) // 2 + 1) for _ in range(3)]; y4 = tot - sum(ys)
            if not (0 <= y4 <= (Q - 1) // 2): continue
            ys.append(y4); ws = [(y if t < L else (Q - y) % Q) for t, y in enumerate(ys)]
            if sum(1 for w in ws if w <= (Q - 1) // 2) != L: continue      # y = 0 edge
            l, y, s0, s1 = check(ws); seen.setdefault(L, {})[tot - Q] = ("1" if s1 < s0 else "tie" if s1 == s0 else "0")
print("mismatches", bad, "of", n)
for L in sorted(seen): print("L =", L, {k: seen[L][k] for k in sorted(seen[L])}, "(key: sum y - q -> min-distance decision)")
print("repository rule (sum y >= q-1) on w = 4 x (q-1)/4:", check([(Q - 1) // 4] * 4))
