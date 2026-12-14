# M1 — frozen first-pass derivation (guided independent check)

Frozen 2026-12-14, before any comparison. Research only: no parameter adoption, no deployment claim; Decision-NTRU and
ring-LWE stay symbolic. Nothing below changes the generator, the solver, a parameter or a tag.

## 0. Exposure statement

* Pins: `openai/math` `0a7d702ba75db81ba09de7600adeefcd637588c1`; archive `6d3c93f`; `falcon.py`
  `5145a818c9512b4a443507d3375e75dae3076af6` (read `ntrugen.py` only).
* Read before writing this file: the adviser's instruction and `Devin-brief.md`; in the archive at `6d3c93f`
  `PILOT4_N2048.md`, `PILOT3_N2048.md`, `IBE_BURN.md` and `extract/{n2048,n2048_p2,n2048_p3,p2_solver,pilot_solver,
  p4_refusals,p3_solvable,gs_accept_2048}.py` with their stored JSON outputs.
* **Disclosed route (why this is "guided", not blind).** The prompt and brief state Astra's claim
  "D = gcd(n(g), n(f), n(f+g), …, n(f+2047g)) = 1 ⇔ fG − gF = q solvable", the predicted rate "3.0226%–3.0230% of
  proposals before the norm filter", and name the tools to try (uniform residues, characteristic functions, a
  determinant rank bound). P4 already contains the shift identity h = f + a g and the parity obstruction. I knew all
  of that before deriving anything.
* **Not opened:** commit `420a045` (`puncture/burn/ibe/m1/`), Astra's `math-note.md`, `prime_model.py`, `review.md`
  or any of their outputs.
* Not yet done at this freeze: the manuscript review (ERH, tensor geometry, …), Lean Comparator runs, Appendix A.1
  at Q(ζ_4096), prior-art search, families 379–381, ML-KEM comparison. None of them is used below; nothing below
  relies on any result of the release.

Notation. R = Z[x]/(x^N + 1), N = 2048, K = Q(ζ_4096), R = O_K. n(·) = N_{K/Q} = Res(·, x^N + 1). For a rational
prime p: above 2 there is one prime (x + 1, 2), residue field F_2, totally ramified; above odd p there are
r = N/d primes of norm Q = p^d, d = ord(p mod 4096), unramified. p splits completely iff p ≡ 1 (mod 4096);
the first such primes are 12289, 40961, 61441, 65537, 86017, 114689, 147457. Both q are ≡ 1 (mod 4096).

## A. The criterion

**A.1 (solvability is an ideal condition).** fG − gF = q has a solution (F, G) ∈ R² iff q ∈ (f, g). If f or g is a
unit modulo q, then q ∈ (f, g) iff (f, g) = R.
*Proof.* First sentence: definition. If f is a q-unit, (f) + (q) = R, so (f, g) + (q) = R; with q ∈ (f, g) this gives
(f, g) = R. Conversely trivial. ∎
Without a q-unit the two differ: f = g·u-type pairs lying in a prime above q are solvable with (f, g) ≠ R
(`crit.py small` finds them: 81 of 4000 at n = 8, q = 17).

**A.2 (what the scalar solver tests).** The tower solver returns iff gcd(n(f), n(g)) = 1 (and the reduction does not
hit its limit). gcd(n(f), n(g)) = 1 ⇒ (f, g) = R, since n(f) ∈ (f). The converse fails: p | gcd(n(f), n(g)) only says
f ∈ P and g ∈ P′ for primes P, P′ above p, possibly different. So
refused ∧ solvable (for q-units) ⇔ no prime ideal contains both, but some rational p has f ∈ P, g ∈ P′, P ≠ P′.
At p = 2 there is a single prime, so 2 | gcd ⇔ common prime above 2 ⇔ f(1), g(1) both even ⇔ unsolvable (q odd).

**A.3 Theorem (shifted norms, completeness).** Let D = gcd(n(g), n(f), n(f+g), …, n(f+(N−1)g)). Then
D = 1 ⇔ (f, g) = R. Hence for f or g a q-unit: D = 1 ⇔ fG − gF = q solvable.
*Proof.* (⇒) If a prime P ⊇ (f, g), P | p, then g and every f + a g lie in P, so p | D.
(⇐) Let (f, g) = R and p a prime; I show p ∤ n(g) or p ∤ n(f + a g) for some 0 ≤ a ≤ N − 1. Assume p | n(g). Let
P_1..P_r be the primes above p; B = {i : g ∉ P_i}, so |B| ≤ r − 1. For i ∉ B, f ∉ P_i (coprimality), so f + a g ∉ P_i
for every a. For i ∈ B, f + a g ∈ P_i iff a ≡ t_i := −f/g in R/P_i ≅ F_Q; that pins at most one residue class of a
mod p (none unless t_i ∈ F_p). So the bad a fill at most r − 1 residue classes mod p.
 – p = 2: r = 1, no bad a.
 – p ≡ 1 (4096): r = N, p > 4096, a = 0..N−1 are N distinct classes, at most N − 1 bad.
 – other odd p: d = 2^k ≥ 2, v_2(p^d − 1) = v_2(p² − 1) + k − 1 ≥ 12, so r = N/2^k ≤ 2^{v_2(p²−1)}/4; one of p ± 1 has
   2-adic valuation 1 and the other m with 2^m ≤ p + 1, so r ≤ 2^{m−1} ≤ (p+1)/2. Bad classes ≤ r − 1 < min(p, N),
   and a = 0..N−1 covers min(p, N) distinct classes.
A good a has f + a g in no prime above p, i.e. p ∤ n(f + a g). ∎
Ramification plays no role beyond p = 2 having one prime; non-split primes are easier (fewer primes, and t_i must
lie in the prime field).

**A.4 (N shifts are necessary in the worst case).** For every completely split p there are f, g with (f, g) = R and
p | gcd(n(g), n(f), …, n(f+(N−2)g)): take g ≡ 0 at one root and 1 at the others, f ≡ 1 at that root and −(i−1) at the
i-th other root. `crit.py tight` builds it by inverse NTT: n = 8, p = 17; n = 16, p = 97; **N = 2048, p = 12289**
(coefficients ≤ 6144; running gcd over g and shifts 0..2046 is exactly 12289; gcd(n(g), n(f+2047g)) = 1). So the
list in Astra's statement cannot be shortened as a worst-case theorem, although random inputs need 1–3 shifts.

**A.5 (per-prime good shifts versus one global shift; what a solver needs).** D = 1 lets different primes use
different a. The solver needs one pair with coprime norms. For (f, g) = R such an a ∈ Z always exists: n(g) has
finitely many prime factors, each excludes < p classes (A.3), CRT. It need not lie in 0..N−1, and may be large; then
(F, G) = (U − aG, G) from hG − gU = q, h = f + a g (P4's identity; F and G are then reduced as usual). The mirrored
family (g + a f, f) and, generally, any unimodular change (f, g) → (αf + βg, γf + δg), αδ − βγ = ±1 over Z, works
the same way. I have no bound on the least global a in terms of N alone, and do not claim one.

**A.6 (what a proper partial gcd proves).** For any finite set A, D_A = gcd(n(g), n(f + a g) : a ∈ A):
D_A = 1 ⇒ (f, g) = R (sound, any A). D_A ≠ 1 with |A| < N proves nothing by itself; but every prime ideal containing
(f, g) lies above a prime of D_A, so (f, g) = R ⇔ for each prime p | D_A, gcd(f, g, x^N + 1) = 1 in F_p[x]. That
needs the primes of D_A (in practice small split primes; an unfactored cofactor leaves the case undecided).
The direct test is cheaper than N norms: one norm gcd and one F_p[x] gcd per prime of gcd(n(f), n(g)).

**A.7 Checks (finite experiments, not proofs).** `crit.py small`: HNF of the Z-lattice of (f, g) as second method;
n = 8/16/32, 4000/4000/2000 pairs: D = 1 ⇔ (f, g) = R with 0 violations; q-units: D = 1 ⇔ solvable with 0
violations; scalar gcd ≠ 1 with (f, g) = R seen 373/95/61 times. `crit.py p4`: replay of all 113 P3 refusals with the
full N-shift D (output added to `out/crit_p4.json` when the run ends; see the results section).

**Status.** A.1–A.6 are elementary and proved here. I expect them to be folklore (prior-art search still to do); I
claim no novelty. This is a diagnostic about the refusal branch, not a cryptographic statement.

## B. Refusal probability before the norm filter

**B.1 Model ν (independent uniform residues).** For each prime ideal P, the residues of f and g in R/P are
independent and uniform, independently over P. Then, with u_p = 1 − (1 − 1/Q)^r = ν(p | n(f)):

| event | ν |
|---|---|
| no common prime above p | (1 − Q^{-2})^r |
| p ∤ gcd(n(f), n(g)) | 1 − u_p² |
| f, g q-units | (1 − 1/q)^{2N} |
| T = q-units ∧ solvable ∧ refused | (1 − 1/q)^{2N} [ ∏_{p≠q}(1 − Q^{-2})^r − ∏_{p≠q}(1 − u_p²) ] |

p = 2 contributes 3/4 to both products (single prime). The CRT makes the residues at finitely many distinct prime
ideals jointly uniform for f uniform in a large box; ν is the natural-density law (a standard fact for lattice points
in boxes; the infinite product needs a tail argument which I do not give for the Gaussian law).

**B.2 Numbers (`model.py`, mpmath interval arithmetic, all primes < 10^6 and the 24,732 completely split primes
< 10^9; tails enclosed by Σ_{n≡1 (4096), n>X} n^{-2} ≤ 1/(4096(X − 4096))).**

| | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| ν(T), share of all proposals | [0.0226650, 0.0226658] | [0.0226594, 0.0226602] |
| ν(refused ∣ q-units, solvable) | [0.0302279, 0.0302290] | [0.0302278, 0.0302289] |
| ν(q-units ∧ impossible mod 2) | 0.249939 | 0.249878 |
| ν(q-units ∧ refused) | [0.272616, 0.272618] | [0.272550, 0.272551] |
| ν(T)/ν(q-units ∧ returned) | [0.031170, 0.031172] | [0.031170, 0.031172] |

p = 12289 alone gives u² = 0.023566 of the 0.0302; 40961 gives 0.00238, 61441 0.00107, 65537 0.00095.

**Frozen prediction and a flagged discrepancy of wording.** In model ν the solvable-but-refused mass is
**2.2665% of proposals** (2.2659% at the smaller q). The interval "3.0226%–3.0230%" quoted to me for "proposals before
the norm filter" coincides with my **conditional** value ν(refused ∣ q-units ∧ solvable) = 3.0228%–3.0229%, i.e. a
share of solvable q-unit proposals, not of proposals. Either Astra's denominator is the solvable proposals, or the
two derivations differ; to be settled at the comparison. My enclosure is wider than 3.0226–3.0230 on neither side:
it sits inside it.

**B.3 What is proved for the ideal law (independent rint(N(0, σ²)) coefficients) — `fourier.py`.**
φ(θ) = E e(θX) satisfies |φ(θ)| ≤ e^{−2π²σ²θ²} + 3e^{−π²σ²/2} for |θ| ≤ 1/2 (Poisson summation; the rounding only
multiplies each term by a sinc ≤ 1). The residue vector of f at the N primes above a split p is the negacyclic NTT of
the coefficients, so for a character c ≠ 0 supported on a set I of primes,
E e(Σ c_i f(w_i)/p) = ∏_j φ(λ_j/p), λ_j = Σ_{i∈I} c_i w_i^j.
 * |I| = 1: Σ_j (λ_j/p)² computed exactly for every coset of F_p^*/μ_4096. Result: every single residue f mod P is
   uniform within 2·6N·e^{−π²σ²/2} < e^{−13811} for p = 12289, 40961, 61441, 65537 **and for p = q** (both q).
   So P(f ∈ P) = 1/N(P) to that accuracy: *proved*.
 * Parity: P(f(1) even) = ½(1 + φ(½)^N), |φ(½)| ≤ 4e^{−π²σ²/2}: P(impossible mod 2) = 1/4 within e^{−10^4}: *proved*.
 * |I| = k ≥ 2 ("determinant rank bound"): the windows (λ_j..λ_{j+k−1}) are N distinct nonzero points of Z^k
   (orbit of a companion matrix whose eigenvalues w_i have w_i^s ≠ 1, 0 < s < N), hence
   Σ_j λ_j² ≥ m_k/k with m_2 = 668,204, m_3 = 76,332, m_4 = 27,848 (least sum of squared lengths of N distinct nonzero
   lattice points). Joint uniformity error δ_k ≤ 2e^{−2π²σ² m_k/(k p²)}:

   | ln δ_k ≤ | p = 12289 | 40961 | 61441 | q |
   |---|---|---|---|---|
   | k = 2, larger q | −243.9 | −21.3 | −9.1 | useless |
   | k = 2, smaller q | −121.6 | −10.3 | −4.2 | useless |
   | k = 3, larger / smaller q | −17.9 / −8.6 | useless | useless | useless |
   | k = 4 | −4.4 / −1.9 | useless | useless | useless |

 * Bonferroni to order 2 then gives, for both q, *proved*: 0.15277 ≤ P(12289 | n(f)) ≤ 0.16666 (uniform value
   0.153513), hence 0.02334 ≤ P(12289 | n(f) ∧ 12289 | n(g)) ≤ 0.02778 (uniform 0.023566); for 40961 at the larger q
   0.04760 ≤ P ≤ 0.05000. For p = q only the union bound P(f not a q-unit) ≤ N/q(1 + tiny) is proved.

**B.4 Where the proof stops.** (a) Order-k joint uniformity for k ≥ 3 (k ≥ 2 beyond 40961): the lattice-point bound
decays like N^{2/k}/p² and dies; the events "p | n(f)" are unions over 2048 primes whose exact probability needs all
orders, so the uniform value u_p is bracketed, not proved. An exact minimum of Σλ_j² over characters (instead of
m_k) would improve constants but I have not computed it. (b) "(f, g) = R" is an intersection over infinitely many
primes; for p ≫ σ·N the residues are certainly not uniform (|f(w)| is bounded), and I have no rigorous tail for the
Gaussian law, only the ν tail. (c) Intersections across different primes (12289 with 40961, parity with either)
need mixed-modulus characters; parity × single odd prime ideal is fine (CRT modulus 2p, same k = 1 computation
would do) but is not carried out. (d) The NumPy program draws binary64 normals and rounds; I treat it as the ideal
law and have not bounded the difference. So: ν(T) = 2.2665% is a **model value/heuristic**, with rigorous brackets
only for the single-prime ingredients above; the experiment in C.3 tests it.

## C. Conditioning on the Gram–Schmidt filter

**C.1 The filter.** gs_norm = max(‖(f, g)‖², q² · (1/N) Σ_k 1/(|f(ζ_k)|² + |g(ζ_k)|²)) over the N complex embeddings
ζ_k = e^{iπ(2k+1)/N}; pass iff ≤ 1.17² q. It is a function of the archimedean absolute values only; it is invariant
under f → −f, g → −g, (f, g) → (g, f), x → x^j (j odd) and x-multiplication.

**C.2 What can be said, and where it stops.**
 * The filter is not independent of residues in general: both are functions of the same 4096 integers.
 * Parity: f(1) mod 2 is the parity of the coefficient sum; the pass event is a function of |f(ζ_k)|, |g(ζ_k)|.
   Changing one coefficient by ±1 flips the parity and moves the first term ‖(f, g)‖² by about 2σ, against a
   spread of that term of order σ²√N; the threshold 1.17² q equals its mean 2Nσ². A coupling argument along these
   lines would bound |Cov(pass, parity)| by the probability that the filter margin lies within a relative
   O(1/(σ√N)) window of the threshold, times a constant; I have not made the second (Gram–Schmidt) term of the
   max rigorous under that coupling, so I have **no proof** of a covariance bound, only this heuristic that the
   covariance is small.
 * Split-prime zero events: {f ∈ P} is a condition on a lattice coset of index p in Z^N; the pass region is a fixed
   "smooth" region at scale σ in R^{2N}. A Fourier argument as in B.3 with the Gaussian restricted to the pass region
   would need the Fourier decay of the indicator of the pass region along the directions λ(c)/p; the region is
   rotation-like-invariant only under the finite symmetry group above. This is where the proof stops; I state
   **conjecture C**: conditional on passing, single-prime residues are uniform up to O(1/σ)-relative errors, so the
   post-filter T share stays near 2.27% of norm-passing proposals and the conditional refused∣solvable near 3.02%.
 * The final admitted law (norm pass ∧ q-units ∧ solver returns) is a further conditioning that *removes* T; the T
   share is to be reported per norm-passing proposal and per returned key (model: 3.117 per 100 returned keys).

**C.3 Predeclared experiment (`exp_gs.py`, `run_gs.sh`; code hashes in `out/gs/CODE_SHA256`, written before the
run).** Per q: 8 streams, seeds 2026121400 + 100k + i (k = 0: q = 16,760,833; k = 1: q = 8,380,417; i = 0..7), each
stopped at its 5000th norm pass ⇒ 40,000 norm passes per q, negative-binomial stopping. Every proposal is classified
(norm pass, parities, q-unit flags, scalar gcd, common prime ideal via F_p[x] gcd, shifts ±1..±4 for T cases) and
kept. Moduli are never pooled. The filter is recomputed with a binary64 FFT (`gs_ratio`), compared against
`ntrugen.gs_norm` by `check_gs.py`; proposals with margin within 10^{-9} of 1 are to be reported as undecided.
Predeclared comparisons: (i) pre-filter T share vs ν(T); (ii) post-filter T share vs pre-filter (two-proportion,
Wilson intervals); (iii) pass × parity and pass × {12289 | n(f)} 2×2 tables; (iv) P3/P4's 12/311 (a sample stopped
at 299 returned keys: denominator = norm-passing, q-unit, solvable proposals) against ν = 3.0228% and against the
post-filter estimate, with an exact binomial interval.

**C.4 Fixed shift sets in model ν (`shifts.py`).** ν(q-units ∧ solvable ∧ every pair (f + a g, g), a ∈ A, refused) by
inclusion–exclusion over A with the per-prime factor P_p(S) = (1 − 1/Q)^r + c_S^r − d_S^r (formula and derivation in
the script header). Values are appended to the results section. These are model values; the provable statement is
A.3/A.4 (worst case needs N shifts) plus A.5 (a global shift exists).

## Results at freeze

See `RESULTS_AT_FREEZE.md` (generated from `out/` by `summ.py`), committed with this file.

Reading of the results against the frozen predictions (written after the runs, before any comparison):
pre-filter T share 2.2937% (q = 16,760,833; 95% CP 2.2666–2.3210) and 2.2673% (q = 8,380,417; 2.2405–2.2944) against
ν(T) = 2.2665% / 2.2659%: the larger-q estimate sits at the upper edge of its interval (z ≈ 1.96), the smaller-q one
is central; I read this as agreement, not as a detected deviation. Post-filter: 2.2700% and 2.2875% of norm-passing
proposals (908 and 915 of 40,000); no dependence of the norm pass on parity, on refusal or on T is detected
(|z| ≤ 1.7, signs opposite at the two q). Resolution: a relative change of the T share by about ±6.5% under the filter
cannot be excluded at either q. Conjecture C stays a conjecture.

Code hashes: `CODE_SHA256_AT_FREEZE` (all scripts), `out/gs/CODE_SHA256` (written before the predeclared run).
Environment: Python 3 with python-flint, gmpy2, mpmath, numpy, scipy (versions in `ENV_AT_FREEZE.txt`).
