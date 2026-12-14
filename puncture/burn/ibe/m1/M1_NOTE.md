# M1, first note: a shifted-norm criterion for solvability of the NTRU equation

2026-12-14. One AI author; no reader yet; no prior-art search done. Written without Astra's derivation, tests or M1 brief
(the sandbox files did not reach me); only the statement of Astra's criterion was seen. Nothing here changes a
parameter, an assumption, the generator's predicate or a tag. The archive is at `6d3c93f` before this note.

## 1. Statement

R = Z[x]/(x^n + 1), n a power of two, K its fraction field, n(h) = |N_{K/Q}(h)|. For f, g ∈ R and a set S ⊂ Z put

    D_S(f, g) = gcd( n(g), n(f + k g) : k ∈ S ).

**Theorem.** D_{0,…,n−1}(f, g) = 1 ⇔ (f, g) = R. *(Astra's criterion, with n = 2048.)*

**Corollary.** If f is invertible mod q, then fG − gF = q has a solution (F, G) ∈ R² ⇔ D_{0,…,n−1}(f, g) = 1.
(⇐: 1 ∈ (f, g). ⇒: q ∈ (f, g); a prime ideal containing f and g would contain q, so f would not be a unit mod q.)

**Tightness (mine).** For every prime p ≡ 1 (mod 2n) there are coprime f, g with p | D_{0,…,n−2}(f, g). So n shifts
(n + 1 norms) cannot be reduced to n − 1 consecutive shifts in general.

## 2. Proof

(⇐) If a prime ideal P ⊃ (f, g), its norm p^d divides n(g) and every n(f + kg), so D_S ≠ 1 for every S.

(⇒) Suppose a prime p divides D_{0..n−1}. Let r be the number of primes of R above p.
- *r ≤ p, or r = n and p > n.* For odd p, r = n / ord(p mod 2n) with ord = 2^j. If j = 0 then p ≡ 1 (mod 2n), r = n, p > n.
  If j ≥ 1, v₂(p^{2^j} − 1) = v₂(p² − 1) + j − 1 ≥ log₂(2n) gives p ≡ ±1 (mod 2n/2^j) = (mod 2r), so p ≥ 2r − 1 ≥ r. For p = 2, r = 1.
- Put m = min(p, n) and take k = 0, …, m − 1: these are distinct mod p, and m ≥ r. For each k choose a prime P_k | p with
  f + kg ∈ P_k (possible because p | n(f + kg)); choose P* | p with g ∈ P*.
- If P_k = P_{k'} for some k ≠ k': (k − k')g ∈ P_k and k − k' is a unit mod p, so g ∈ P_k, hence f ∈ P_k.
- Otherwise the m ≥ r primes P_k are distinct, hence are all primes above p, so P* = P_k for some k and f ∈ P*.
Either way a prime contains f and g. ∎

The proof shows more: for a given p, any S with at least r_p residues mod p suffices. The shifts {0, 1, −1} are a
theorem only against primes with at most 3 primes above them (p ≢ ±1 mod 8 when n ≥ 8); for the others they are a
heuristic that can fail (section 3).

*Tightness.* p ≡ 1 (mod 2n) splits into n primes P_0..P_{n−1} (evaluation at the n roots mod p). By CRT choose g ≡ 0 at
P_0 and 1 elsewhere, f ≡ 1 at P_0 and ≡ −k at P_{k+1} for k = 0..n−2. Then p | n(g), p | n(f + kg) for k ≤ n − 2, and no
prime above p contains both. Adding multiples of p to f removes accidental common primes elsewhere.

## 3. Checks (`m1/dcrit_small.py`, `m1/dcrit_2048.py`; finite)

Independent definition used for small n: (f, g) = R iff the 2n rotations of f and g span Zⁿ (integer row reduction).

| Test | Result |
|---|---|
| n = 2, all 28,561 pairs with coefficients in [−6, 6] | D_{0..n−1} = 1 ⇔ coprime: 0 mismatches |
| n = 4, all 390,625 pairs with coefficients in [−2, 2] | 0 mismatches; {0, 1, −1} misses 320 coprime pairs, {0, 1} 1,280, {0} 20,992 |
| n = 8, 20,000 random pairs | 0 mismatches; {0, 1, −1} misses 142 of 14,498 coprime pairs |
| Tightness examples, (n, p) = (4, 17), (8, 17), (16, 97) | coprime, p divides D_{0..n−2}, D_{0..n−1} = 1 (3/3) |
| N = 2048: all 113 solver refusals of the P3 trial | the 12 solvable: D_{0,1,−1} = 1 (12/12); the 101 impossible: D even (101/101) |
| The same 12, shift 1 alone | gcd(n(g), n(f), n(f+g)) = 1 in 8; still 12289 in 4, which need the shift −1 (the four with a = −1 in P4) |

No subset S ever certified a non-coprime pair (it cannot, by ⇐).

## 4. What it is and is not

- It classifies a refusal *exactly* without solving: stop the running gcd at 1; if n + 1 norms leave D > 1, no solution exists.
  In the trial 3 norms beyond n(g) always sufficed, and the mod-2 test settles the impossible ones at once.
- It does **not** change the generator. Admitting pairs with D = 1 would be a different key law (P4 §1).
- Originality is not claimed. The argument is a standard prime-avoidance / pigeonhole one; I have not searched the
  literature (NTRUSolve variants, "coprime norms" tests in Falcon and its descendants).
- Astra's refusal-rate enclosure (3.0226–3.0230% before the norm filter) and its prime enumeration are **not** checked here.
- `openai/math` at `0a7d702` exists and contains the December 12 release named by Astra (checked: the commit, `history.md`,
  `lean/docs/384.md`). I have not read the manuscripts or built the Lean proofs, and nothing in this note uses them.

## 5. Comparison with Astra's note (received after this note was committed at `420a045`)

Astra's `math-note.md` §1 states the same theorem with the same proof (per-prime avoidance, min(p, N) ≥ r via the 2-adic
order); I find no step that fails, and the two derivations agree. Differences:
- Astra adds a constructive consequence (Bézout combination of norms and adjugates gives fU + gV = 1). Not checked by running it.
- The tightness examples of section 2 are not in Astra's note.
- Astra's 12-case result (shift −1 needed in 4, +1 in 8) equals section 3's.
- `prime_model.py` rerun here: output identical to `prime_model.txt` (enclosures 0.0302263–0.0302295 at both q). This
  reproduces the arithmetic only. The analytic steps of Astra's §3 (Fourier estimate, Bonferroni comparison, large-prime
  tails) are **not** reviewed here; the local value b_12289 = 0.0235525 is confirmed from the formula.
- The law in Astra's §3 is the ideal rounded-normal proposal before the norm filter; P4's 12/311 is after it. Not comparable.
