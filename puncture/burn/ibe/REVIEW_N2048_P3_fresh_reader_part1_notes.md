# Part 1 notes — frozen before opening PILOT3_N2048.md, IBE_BURN.md §4h, or any p3_* / n2048_p3 / fail_2048_iv file

Reader: an AI reader (Devin), not a human cryptographer. Archive read at tag `ibe-n2048-pilot-p3` (c714900);
falcon.py at 5145a81. All code below is my own, kept outside the repository (`part1/`); the repository was not modified.
Files read for Part 1: REVIEW_BRIEF_N2048_P3.md, PILOT_N2048.md, PILOT2_N2048.md, IBE_BURN.md §3.7–§3.11, §4b, §4c,
fail/fail_2048.py, fail/fail_2048_k.py, extract/{tree_cert, centre_cert, extract_e1, p2_setup, n2048, n2048_p2,
pilot_budget, cert_c1 (constants only), extract_bench}.py, extract/pilot_budget.json, falcon.py ntrugen.py.

## Q1. max ‖w ± Jw‖₁ = 4N = 8192 (two blocks), 2N = 4096 per block

Proof. In one block write w = Σ_{i<N/2} (a_i x^i + b_i x^{i+N/2}). Since x^N = −1,
x^{N/2}·w = Σ (a_i x^{i+N/2} − b_i x^i), so (Jw)_i = −b_i and (Jw)_{i+N/2} = a_i. J therefore acts on each of the
N/2 coordinate pairs (i, i+N/2) as (a, b) ↦ (−b, a). On one pair
  ‖(w+Jw)‖₁ = |a − b| + |a + b| = 2 max(|a|, |b|),   ‖(w−Jw)‖₁ = |a + b| + |b − a| = 2 max(|a|, |b|).
With |a|, |b| ≤ 2 each pair contributes at most 4; there are N/2 pairs per block and two blocks, so
‖w ± Jw‖₁ ≤ 4·N = 8192, with equality iff every pair has max(|a_i|, |b_i|) = 2 (e.g. w = (2,…,2)). ∎
Also J is orthogonal and antisymmetric on each pair, so ⟨w, Jw⟩ = 0 and ‖w ± Jw‖₂² = 2‖w‖₂² exactly.
Note: the bound 2N (one block's worth) is NOT valid for the two-block vector; a statement "‖a‖₁ ≤ 2N" for
a = w ± Jw with w of length 2N would be wrong by a factor 2. For repetition 1 (a = w) max ‖w‖₁ = 2·2N = 4N too.
Code: `part1/q1_check.py` — exhaustive for N = 2, 4, 6, 8 (one block: max = 2N for both signs), J checked against
polynomial multiplication, identity ‖w ± Jw‖₁ = 2 Σ max(|a|,|b|) on 100 random w at N = 2048, all-2 vector gives 8192.

## Q2. Law of V and rigorous bounds

Law. e² takes 0, 1, 4 with probabilities 6/16, 8/16, 2/16; so
  P(V = v) = [x^v] (6 + 8x + 2x⁴)^4096 / 16^4096,  0 ≤ v ≤ 16384
  = 16^-4096 Σ_{b ≤ v/4} C(4096, b) C(4096−b, v−4b) 2^b 8^(v−4b) 6^(4096−(v−4b)−b).
E V = 4096. P(V = 0) = (3/8)^4096 > 0 (about 2^-5796): the support includes v = 0, where a = 0, a·s = 0 and the
failure event is impossible, so the term is exactly 0 (g(0) must be read as 0, not evaluated: the formula is 0·exp(−∞)).
Code: `part1/q2_bounds.py`. Exact integers c_v by Kronecker substitution in gmpy2; checked Σ c_v = 16^4096,
Σ v c_v = 4096·16^4096, and 16 sample coefficients against the multinomial formula. No float truncation (the
archived fail_2048.py drops probabilities below 1e-200 and uses binary64 convolution; so it is not rigorous).
Bound per v (IBE_BURN §4c(b) comparison lemma as I read it): with C = 512·rep, n = 4096 coordinates of s,
‖a‖₂² = rep·v (rep 2 uses ‖w ± Jw‖₂² = 2V from Q1), T' = T − ‖a‖₁/2 with ‖a‖₁ ≤ 4N = 8192 (Q1), so T' = T − 4096
for all three configurations,
  g(v) = C · exp(n / (24σ²)) · σ√(rep·v) / (T' √(2π)) · exp(−T'² / (2σ² rep v)),  σ = η·1.17·√q.
Sum of P(V=v)·min(1, g(v))^k in mpmath interval arithmetic (120 bits), upper endpoint taken; σ widened by 1e-12
relative. Transfer to the real sampler: (·R_513^k)^(512/513) with ln R_513 per extraction from pilot_budget.json
(that figure is P1's, taken as given here, widened upward by 1e-9 relative; it is an input I did not re-derive).

| config | q | du, dv, rep | T | T' | k = 1 forward | k = 1 transferred | k = 4 forward | k = 4 transferred |
|---|---|---|---|---|---|---|---|---|
| 1 | 16760833 | 24, 3, 1 | 3142653 | 3138557 | 2^-39.9200 | 2^-39.8422 | 2^-156.766 | 2^-156.460 |
| 2 | 16760833 | 24, 4, 1 | 3666429 | 3662333 | 2^-56.1554 | 2^-56.0459 | 2^-219.413 | 2^-218.985 |
| 3 | 8380417 | 23, 3, 2 | 3142652 | 3138556 | 2^-38.9200 | 2^-38.8441 | 2^-152.765 | 2^-152.468 |

(log2 upper bounds, truncated toward zero i.e. toward the weaker bound.) Caveats: (i) the thresholds T come from
fail_2048.checks and from my reading of how rep 2 combines the two copies (T = need2 − 2(2 + Dv)); if the archive's
P3 reading of the config-3 threshold or shift differs, the config-3 row differs. (ii) The k = 4 figure is
E[min(1,g(V))^4] — four slots sharing the same V (shared coins), the P2 correction. (iii) The lemma itself (§4c(b))
was used, not re-proved.

## Q3. Solvability of fG − gF = q

Let R = Z[x]/(x^N + 1), N = 2048, I = (f, g).
Claim. If f is invertible mod q, then fG − gF = q has a solution (F, G) ∈ R² iff I = R, iff for every prime p the
polynomials f, g, x^N + 1 have no common factor in F_p[x] (no maximal ideal of R contains both f and g).
Proof. Solvable ⟺ q ∈ I. If I = R, trivially. Conversely f invertible mod q gives u with fu ≡ 1 mod q, so
1 ∈ (f) + (q) ⊆ I + (q); if q ∈ I this is I, so I = R. Maximal ideals of R are (p, φ(x)) with φ an irreducible
factor of x^N + 1 mod p, giving the last form. ∎ (Without invertibility mod q the criterion is q ∈ I, weaker.)

Norm criterion. gcd(N(f), N(g)) = 1 ⟹ I = R (N(f) ∈ (f), N(g) ∈ (g)). The converse is FALSE:
gcd(N(f), N(g)) = 1 is sufficient, not necessary.
Counterexample class. Every odd prime p splits in R into N/d ≥ 2 distinct primes P_1, P_2, … (d = order of p mod
4096 ≤ 1024, since (Z/4096)^* is not cyclic). Take f ∈ P_1, g ∈ P_2 with no prime ideal of R containing both.
Then p | N(f) and p | N(g), but I = R.
Explicit: p ≡ 1 (mod 4096), e.g. 12289 or 40961; r_1 ≠ r_2 roots of x^N + 1 mod p; f ≡ x − r_1, g ≡ x − r_2 mod p
(f(r_1) ≡ 0, g(r_2) ≡ 0, f(r_2), g(r_1) ≢ 0). p divides both norms; P_1 = (p, x − r_1) ∌ g, P_2 ∌ f.
For p = 2 there is exactly one prime, (2, 1 + x), with residue field F_2: 2 | N(f) ⟺ f(1) even ⟺ f ∈ (2, 1+x).
So "both norms even" ⟺ "f(1), g(1) both even" ⟹ unsolvable; for the prime 2 the norm test is exact.
Hence: unsolvable ⟹ gcd > 1; gcd even ⟹ unsolvable; gcd odd > 1 ⟹ undetermined by the norms (usually solvable).

Consequence for the pinned solver. falcon.py `ntru_solve` (ntrugen.py) descends by field norms to degree 1 and
raises ValueError iff gcd(N(f), N(g)) ≠ 1. It therefore refuses some solvable pairs. Size (heuristic, f, g uniform
mod each degree-1 prime; `part1/q3_predict.py`): Σ over p ≡ 1 mod 4096 of P(p | both norms, no common prime)
≈ 3.0 % (12289 alone 2.36 %), P(common odd degree-1 prime) ≈ 1.7·10^-5, P(both even) ≈ 1/4; so about
0.75 × 3.0 % ≈ 2.3 % of proposals should have an odd gcd > 1.
Experiment (`part1/q3_experiment.py`, 4000 Gaussian proposals at N = 2048, q = 16760833, σ_fg = 1.17√(q/2N), no
norm filter; gcd by falcon.py's field_norm tower, then for each prime p | gcd an exact gcd(f, g, x^N+1) in F_p[x];
all gcds factored completely by primes < 2·10^6, 0 undecided):
  gcd = 1: 2954;  gcd even: 957 (all unsolvable);  gcd odd > 1: 89, ALL 89 SOLVABLE.
So about 2.2 % of proposals (≈ 2.9 % of the solvable ones; 95 % interval roughly 1.8–2.7 % of proposals) are solvable
pairs that the pinned predicate refuses. This affects the admitted key law (it is "norm-coprime", a strict subset of
"solvable"), not the correctness of any returned key. Any text that says the solver refuses exactly the unsolvable
pairs, or that the gcd condition is "the" solvability condition, is wrong; "sufficient, not necessary" (PILOT2) is right.

## Q4. cabs_hi

Code: centre_cert.py:35 `def cabs_hi(x): return IV(HI(iv.sqrt(x.n2())))`; tree_cert.py:43
`def n2(s): return s.re * s.re + s.im * s.im`. Uses: centre_cert.py:46 (max |L10| over each tree node, x = g10/d00)
and :115 (max |f(z_j)|, max |F(z_j)|).
Can it raise? Yes. `s.re * s.re` is an interval product of two operands that mpmath does not know are equal: if re
straddles 0, the product is [lo·hi, max(lo², hi²)] with a negative lower endpoint. If re and im both straddle 0 (or
im's square does not outweigh it), n2() has a negative lower endpoint and `iv.sqrt` raises
`mpmath.libmp.libmpf.ComplexResult("square root of a negative number")` (`part1/q4_mpmath.py`).
`ComplexResult` is a subclass of ValueError (not of AssertionError).
On which inputs? Exactly when the enclosure of some x (an L10 entry at some node, or f(z_j), F(z_j)) contains 0
in the sense above; at 320 bits that means the exact value is 0 or within ~2^-300 relative of 0. f(z_j) ≠ 0 (f is
invertible), F(z_j) = 0 would need a degenerate key, but L10 = 0 exactly is structural: whenever a node's diagonal
d00 (a real vector) has zero "odd part" under split, the child's g10 = conj(b) is exactly 0 and its enclosure is a
tiny interval around 0 in both coordinates. This happens for every key with f, g, F, G ∈ Z[x²] (then |f|²+|g|² is a
function of z², the split's odd part vanishes), and more generally Z[x^(2^j)].
Does such a key satisfy C0–C3? Yes (L10 = 0 is the best case for every inequality).
Experiment (`part1/q4_even_key.py`, archive's N = 1024 path, q = 8380417; key built by solving at degree 512 with
the pinned ntru_solve and substituting x → x²; fG − gF = q is preserved):
  original setup:  raises ComplexResult (ValueError) from cabs_hi;
  with cabs_hi replaced (monkey-patched in my process only): setup returns, C0 = C1 = C2 = C3 = True,
  width relerr 2^-45.5, centre bound 2^-28.9.
So the answer is yes: a key for which every C0–C3 inequality holds makes cabs_hi raise.
(Side observation, not pursued: the pinned `ntru_solve` called directly on a pair f, g ∈ Z[x²] at N = 1024 did not
return in 14 CPU-minutes — stack was in `reduce` at depth 7; I killed it. Possible non-termination of the pinned
reduce on such inputs; unverified.)
Narrowest sound repair. Only the lower endpoint is at fault and only the upper endpoint is used. |x|² ≥ 0, so
[max(lo,0), hi] is still an enclosure; equivalently
  `cabs_hi(x) = IV(HI(iv.sqrt(IV(HI(x.n2())))))`  (sqrt of the upper endpoint, rounded up; hi ≥ 0 always holds for
  a true enclosure of a non-negative number).
Where the original returns, this returns the same number (upper endpoint of sqrt of an interval is the rounded-up
sqrt of its upper endpoint; checked on 20,000 random intervals), so no verdict changes for keys that used to pass or
to be refused by an inequality; the only change is that keys that used to raise are now decided by C0–C3. It is an
upper bound of |x| in all cases, so nothing unsound can be accepted. `cdiff_hi` (centre_cert.py:38) uses `** 2`,
which mpmath treats as a square (non-negative), so it is not affected. Other n2() uses (D11, w, g11) do not take sqrt.
Treatment. `extract_e1.setup` does not catch it. `extract_e1.keygen_certified` (extract_e1.py:66–84) catches
ValueError: the key is counted as a "refusal", `refused_certs` gets the string "square root of a negative number",
and a fresh proposal is drawn — indistinguishable in control flow from a C0–C3 refusal. `p2_setup.try_setup`
(p2_setup.py:24–28) also catches it in its `except ValueError` branch: {"returned": False, "reason": "square root of
a negative number"}; the AssertionError branch is not involved. Consequences: (1) not a soundness problem (no
uncertified key is returned); (2) the set S(X) = "setup returns" is not "C0–C3 hold": it is smaller, by an
arithmetic artefact of the checker, so any statement "refused ⟺ some C0–C3 inequality fails" is false, and refusal
statistics conflate the two; (3) genuine ValueErrors from anywhere inside setup (any mpmath domain error) are also
silently filed as refusals. For Gaussian proposals the Z[x²] class has negligible probability; I have no evidence
of other inputs with an exactly-zero L10, but did not prove there are none.

## Q5. Where N and η = 1.298280334344292 enter (IBE_BURN.md §3.7 statement+box, §3.10(a), §3.10(b) underflow, §3.11)

(Line numbers of IBE_BURN.md at the tag.)
- §3.7 statement/box (l.808–812): η enters as SIGMIN, the lower edge of the σ' box [SIGMIN, STOP = 1.7773] and the
  third argument of `samplerz_c.samplerz(mu', sigma', SIGMIN)`. N does not enter the per-call statement. Row "Total,
  Lemma X" (l.847) uses σ' ≥ SIGMIN; the attaining cell is at σ' ∈ [1.29828, 1.30202] (l.870, 878). The per-call bound
  4.757092411243042e-12 is therefore valid for any N, provided C2 puts every leaf in the box. N enters only where the
  per-call figure is compared with a budget: cert_c1.py:83–84 `CALLS = 131068 * 2048`, `TARGET = 2^-8 / CALLS` is the
  N = 1024 count (2N = 2048 calls per extraction). At N = 2048 the calls are 4096 per extraction, the per-call target
  halves to 7.28e-12; 4.757e-12 is still below it. The script's printed "certified"/"pool" fields are N = 1024 figures.
- §3.10(a) translation lemma: no N, no η (holds for any tree, any leaf widths, exact recursion). The reduced target's
  size (coefficients in [−q/2, q/2], ‖·‖ ≤ √N·q/2 in C3) depends on N and q, and is re-evaluated per key by C3.
- §3.10(b) underflow (l.1199–1232): "merge cascade, at most ten levels, < 75 p" (l.1218) and the recurrence
  A_k ≤ √2(1+2^-49)A_(k−1) + p "after at most ten levels" (l.1226); "the counts depend only on N" (l.1230).
  INVALID as written at N = 2048: eleven levels, A_11 ≤ 106.84 p < 107 p (A_10 ≤ 74.84 p). Still far below 2^-1000
  (ETA), so the conclusion survives if the allowance in the code is ≥ 107 p; the constants eps_w, c(n), rho(n) need
  the n = 2048 root table (pilot_budget.py recomputes 11 levels, 106.84 p — P1 material).
- §3.11: "Calls i = 1..2N in the pinned order (N = 1024)" (l.1296). (b) ∏ d_i = q^(2N) (l.1317). (c) densities with
  (2πσ²)^N, θ(0,σ)^(2N). (d) (l.1343–1351) τ_i ≥ SIGMIN/(1+2^-24) = 1.29828026, eps(τ) = 2x/(1−x³),
  x = exp(−2π²τ²); |ln(P_exact/P_forward)| ≤ −2N ln(1−eps) + 2N ln θ(0,σ) = 1.4552e-11 at N = 1024. Then
  ln R_513 ≤ 2048·4.757092411243042e-12 + 1.455198e-11 (l.1358–1363).
  At N = 2048 with the same η: nothing in the argument breaks — it uses the explicit theta bound at τ ≥ SIGMIN, not a
  smoothing-parameter statement — but every figure with 2N in it is INVALID if carried over unchanged:
  pointwise bound 1.4552e-11 → 2.9104e-11 (4096·eps; my arithmetic: eps ≈ 7.105e-15); per extraction
  4096·4.757092411243042e-12 + 2.9104e-11 ≈ 1.95142e-8; pool of 131068 extractions ≈ 2.5577e-3 < 2^-8 = 3.906e-3.
  So the pool budget still closes, with margin factor ≈ 1.53 instead of ≈ 3.05.
- η vs Falcon's formula. Falcon's η(N) = (1/π)√(½ ln(4N(1+1/ε))) is ≈ 1.2983 at N = 1024 and ≈ 1.3117 at N = 2048.
  Retaining 1.2983 at N = 2048 means: (i) Falcon's own smoothing/Rényi accounting (ε = 1/√(Q_s λ)) cannot be cited
  for the N = 2048 instance; (ii) the archive's §3.11 does not rely on it, so its bound is valid with the doubled
  figures above; (iii) the leaf box [SIGMIN, STOP] and §3.7 are N-free; whether keys land in the box is C2, per key;
  (iv) σ = η·1.17·√q is smaller than the Falcon-formula σ by 1 %, which is favourable to the reliability bound (Q2)
  and immaterial to the certificate. I found nothing INVALID in principle at N = 2048 with η retained; what is
  invalid is any N = 1024 number or count quoted unchanged: "N = 1024", 2048 calls, ten levels/75 p, 1.4552e-11,
  cert_c1's CALLS/TARGET, and the docstring counts in tree_cert.py.
- Not examined in Part 1: whether STOP = 1.7773 and the |z − μ'| ≤ 19 support bound interact with q = 16760833
  (they are per-call and N/q-free as stated); the N = 2048 root-table constants; §3.8/§3.9 proofs.
