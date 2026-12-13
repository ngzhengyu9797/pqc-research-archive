"""Check of the sentence in IBE_BURN.md 4b(b) about the minimum-summed-circular-distance rule for rep = 4.
Not used by any bound. Encode(0) = 0, Encode(1) = (q+1)/2, y = min(w, q-w).
Claim: min-distance outputs 1 iff sum_t y_t > q + 1 - (k + z)/2, k = #residues in [(q+1)/2, q), z = #residues equal to 0."""
import random
Q = 8380417; E1 = (Q + 1) // 2
cd = lambda a, b: min((a - b) % Q, (b - a) % Q)
# per-residue distance to Encode(1): (q+1)/2 - y on [1, (q-1)/2], (q-1)/2 - y on [(q+1)/2, q) and at w = 0
bad = [w for w in range(Q) if cd(w, E1) != ((Q + 1) // 2 - min(w, Q - w) if 1 <= w <= (Q - 1) // 2 else (Q - 1) // 2 - min(w, Q - w))]
print("residues violating the per-residue formula:", len(bad))
def rules(w):
    y = sum(min(x, Q - x) for x in w); k = sum(x >= E1 for x in w); z = sum(x == 0 for x in w)
    return (sum(cd(x, E1) for x in w) < sum(cd(x, 0) for x in w), 2 * y > 2 * (Q + 1) - (k + z), 2 * y > 2 * (Q + 1) - k, y >= Q - 1)
for w in [(0, 2793472, 2793473, 2793473), (4541697, 77216, 7878154, 4418199), (2095104,) * 4]:
    print(w, "min-dist, formula with z, formula without z, implemented:", rules(w))
random.seed(20261213); mism = 0; T = 2_000_000
pick = lambda: random.choice([0, 1, Q - 1, (Q - 1) // 2, E1, random.randrange(Q), random.randrange(Q),
                              random.randrange(2095000, 2096000), Q - random.randrange(2095000, 2096000)])
for _ in range(T):
    r = rules([pick() for _ in range(4)]); mism += r[0] != r[1]
print("random and boundary 4-tuples:", T, "mismatches min-dist vs formula with z:", mism)
assert not bad and mism == 0
