# M1 — comparison with Astra's bundle and with the parent note, and corrections log

Written 2026-12-14 after the freeze at `b6c619f` (`FROZEN_DERIVATION.md`, `RESULTS_AT_FREEZE.md` and the frozen scripts
are unchanged). One AI author; this is not a human review. Sources compared:

* Astra's bundle `M1/` (zip `M1-ERH-P4-review-b5fa62f33e6c457ab4c5b1eb8a16dba5.zip`): `math-note.md`, `review.md`,
  `prime_model.py`, `shear_test.py`, `numerical_crosscheck.py`, `rice_check.py`, `tower.py`, `positions.json`, outputs.
  `SHA256SUMS` verifies for every listed file.
* Parent note `puncture/burn/ibe/m1/M1_NOTE.md` at `420a045` and `c57941c` (with `dcrit_small.py`, `dcrit_2048.py`).

## 1. The wording question (3.0226%–3.0230%)

`math-note.md` says "between 3.0226% and 3.0230% **among solvable pairs of q-units**" and tabulates separately the joint
probability per proposal, [0.02266382, 0.02266619] (larger q) and [0.02265825, 0.02266062] (smaller q).
**My "discrepancy" is not with Astra's note.** It is with the paraphrase in the first prompt ("3.0226%–3.0230% of
proposals before the norm filter"); the parent note §4/§5 uses the same short form "before the norm filter" without the
denominator. Both of Astra's numbers agree with mine:

| | Astra (`prime_model.txt`) | frozen `out/model_1e9.json` |
|---|---|---|
| per proposal, larger q | [0.02266382224, 0.02266618944] | [0.02266500593, 0.02266575090] |
| per proposal, smaller q | [0.02265825152, 0.02266061873] | [0.02265943522, 0.02266018001] |
| among solvable q-unit pairs, larger q | [0.03022632970, 0.03022953451] | [0.03022790838, 0.03022890194] |
| among solvable q-unit pairs, smaller q | [0.03022628591, 0.03022949150] | [0.03022786497, 0.03022885854] |

Mine lie inside Astra's in all four rows. The two are not the same kind of statement: mine are enclosures of the
*model value* ν; Astra's are claimed enclosures for the *ideal rounded-normal law* (see section 3).

## 2. The criterion (math-note §1, parent note §1–2, frozen A.1–A.6)

All three prove D = 1 ⇔ (f, g) = R by the same per-prime avoidance argument with min(p, N) ≥ r from the 2-adic order.
I find no failing step in either other note. Differences:

| point | Astra | parent | frozen |
|---|---|---|---|
| shifts | any N consecutive integers | 0..n−1 | 0..N−1 (the proof gives any N consecutive: same residues) |
| q-unit hypothesis for "⇔ solvable" | both f and g | f | f or g; counterexample class without it (A.1, `crit_small`) |
| N shifts necessary (tightness) | not stated ("inconclusive") | proved, examples to (16, 97) | proved, examples to **(2048, 12289)** |
| global shift for one solver call | notes that a combined certificate ≠ one transformed solver call (4 of 91 cases) | — | A.5: a global a exists by CRT, no size bound |
| Bézout/adjugate construction | stated | "not checked by running it" | not implemented (see below) |
| partial gcd | "inconclusive unless another obstruction" | sound direction only | A.6: + reduction to F_p[x] gcds at the primes of D_A |

* Adjugate construction (Astra §1 "constructive consequence"): correct as mathematics — if Σ c_i n(h_i) = 1 with
  h_i ∈ {g, f + a_i g}, then n(h_i) = h_i · adj(h_i) gives 1 = f·U + g·V with U = Σ_{i: h_i = f + a_i g} c_i adj(h_i),
  V = c_0 adj(g) + Σ c_i a_i adj(h_i). I have not implemented it at N = 2048: adj(h) has coefficients of ~23,000 bits,
  so the unreduced (F, G) is ~2048 × 23,000 bits per polynomial before reduction; the tower solver on one good shifted
  pair is cheaper. Recorded as "correct, not run".
* Parent's remark "{0, 1, −1} is a theorem only against primes with at most 3 primes above them (p ≢ ±1 mod 8)": correct
  (r ≤ 2 ⇔ p ≡ ±3 mod 8; r is a power of two).
* Astra's "four of the 91 extra cases" (three-way gcd 1 although gcd(n(g), n(f+g)) > 1): reproduced by rerunning
  `shear_test.py` (`(1, False)` 2 + 2). This is the per-prime-versus-global distinction of frozen A.5.
* Experiment agreement: parent's 12/12 and 101/101 at N = 2048 equal `out/crit_p4.json` (113/113). My running gcd uses the order
  a = 0, 1, 2, 3 and reaches 1 after 2, 3, 4 shifts in 8, 3, 1 cases; the parent and Astra use 0, 1, −1 (8 cases with
  +1, 4 needing −1). Same 8; the other 4 are resolved by −1 or by 2/3. No conflict.

**No disagreement on the theorem.** Additions of this session: weaker hypothesis (one q-unit), tightness at the real
size, A.5/A.6.

## 3. Audit of math-note §3 (every analytic step, by hand; `audit_fourier.py` for the rank claim)

Verdict first: **I found no error in §3.1–§3.5.** I checked each inequality below myself; this is one AI reader's
audit, not a proof-assistant check and not a human review.

### §3.1 (low-dimensional Fourier estimate) — correct, and it supersedes my frozen B.3/B.4

* Pull-back: an additive character of the selected residues is f ↦ e(⟨z, f⟩/D), D the product of the active rational
  primes, z ∈ Z^N; nontrivial character ⇒ z ≢ 0 (mod D), so *every* integer lift z′ is nonzero. ✓ (For residue degree
  d > 1 the character is a trace form, still an F_p-linear functional of the coefficients. ✓)
* Rank: mod p the functional kills the ideal I_p of polynomials vanishing at the selected factors, codimension k_p;
  I_p^⊥ is stable under X^{±1} because multiplication by X is a signed permutation (its transpose is X^{-1}) and I_p is
  an ideal; the columns X^j z of the multiplication matrix lie in I_p^⊥, so rank ≤ k_p. ✓ Parity at 2: I_2 = (X + 1),
  codimension 1. ✓ Numerical check at N = 2048 (`out/audit_fourier.json`): rank = k and v_p(n(z)) ≥ N − k in 90/90
  random characters, p ∈ {12289, 40961, 16760833}, k ∈ {1, 2, 3, 8, 32}.
* Smith form ⇒ ∏ p^{N−k_p} | det; det = n(z′) ≠ 0; Hadamard with all columns of length ‖z′‖ ⇒ ‖z′‖^N ≥ D^N/W ⇒
  ‖z′/D‖² ≥ W^{−2/N} ≥ 2^{−1} for W ≤ 2^{1024}. ✓ (holds for every lift, in particular the centred one used next.)
* Characteristic function of rint(N(0, σ²)): Σ_l sinc(π(u+l)) e^{−2π²σ²(u+l)²}; for 0 ≤ u ≤ 1/2 the terms l = 0, −1 are
  each ≤ e^{−2π²σ²u²} and the rest sum to < e^{−2π²σ²u²} (differences ≥ l² and |l|(|l|−1)). So |φ(u)| ≤ 3e^{−2π²σ²u²}. ✓
* Product: 3^N e^{−2π²σ²·(1/2)}; with σ² ≥ 2800.8, π²σ² ≥ 27,643 nats = 39,880 bits against N log₂3 = 3,246 bits:
  < 2^{−36,600} < 2^{−30000}. ✓ Fourier inversion: absolute error ≤ (W − 1)/W times that. ✓
* **Correction to my frozen file.** Frozen B.3 proved joint uniformity only for one prime ideal, and usefully for two only at p = 12289 (three and four
  weakly, larger primes not at all), through a lattice-point count, and B.4(a) said "the proof stops" at higher order. That was a limitation of my method, not of the
  problem: the norm-determinant bound above gives joint uniformity for *any* set of residue constraints of total size
  W ≤ 2^{1024} (e.g. 34 simultaneous split-prime zeros at p < 2^{30}). My k = 1 exact values (Σ(z_j/p)² ≈ 166) are
  consistent with it. B.4(a) and B.4(c) (mixed moduli, parity × odd primes) are **withdrawn as obstacles**.

### §3.2 (simultaneous collisions at ≤ 4 split primes) — correct

* First-zero decomposition: events indexed by the list of first zeros are disjoint and exhaust "≥ 1 zero at each
  p ∈ S, none at q". ✓ Inclusion–exclusion over the ≤ 5N exclusions, truncated at orders 15 and 16, brackets each
  (Bonferroni). ✓ Every term has ≤ 4 + 16 + 1 constraints, log₂W ≤ 21·30 < 1024 (p ≤ 10^9 < 2^{30}), so §3.1 applies. ✓
* Gap between the truncations for the uniform law: (∏x_p)·(Σx_p + N/q)^{16}/16!, and (0.67)^{16}/16! = 7.9·10^{−17}
  < 10^{−16}; Σx_p ≤ 4·2048/12289 = 0.6667 for four primes (in fact ≤ 0.2813 for four *distinct* listed primes: 0.28123 at 12289, 40961, 61441, 65537). ✓
* Term count < N⁴·2^{5N} < 2^{10300}; total Fourier error < 2^{−19700}. ✓
* Two polynomials: P(T ∧ A_S) = P_f P_g − P_f^{even} P_g^{even}; uniform value (3/4)u_q² ∏ s_p. Error
  ≤ 2·2·10^{−16}(∏x_p)² + lower order < 10^{−14}∏x_p². ✓ (generous)

### §3.3 (local to global) — correct

* Bonferroni to order 3/4 over the listed primes for Pr(A); accumulated comparison error ≤ 10^{−14} Σ_{j≤4} e_j(x_p²)
  < 10^{−14}, since Σ x_p² ≤ Σ_{k≥3} 1/(4k²) = 0.0987 < 1/8 (p = 4096k + 1 ≥ 12289 ⇒ x_p < 1/(2k)). ✓ ε = 10^{−12} covers it.
* Pr(C): union over (prime, root) of "f and g both vanish there" within T; upper bound t·c, lower bound t·c − c²/2
  with pair terms bounded without T. ✓ (c = Σ N/p² ≈ 1.70·10^{−5}.)
* Code: `calc()` implements exactly these with directed rounding; elementary symmetric sums by the recurrence
  e_j += a·e_{j−1}. ✓

### §3.4 (unlisted primes: four ranges) — correct

1. Split p ∈ (10^9, 2^{128}]: Σ N²/p² ≤ N²/(4096² K), K = 244,140: 1.024003·10^{−6}. ✓ (= my frozen tail bound.)
2. Non-split, d ∈ {2, 4, 8}, p ≤ 2^{128} (so p^d ≤ 2^{1024}, §3.1 applies to one degree-d factor): order 2^j ⇒
   p ≡ ±1 (mod H), H = 2^{12−j}; each progression ≤ m^{−2d} + m^{1−2d}/(H(2d − 1)), m = H − 1. Total 1.592·10^{−7},
   essentially all from d = 2. ✓ (My frozen model enumerated these primes below 10^6 instead; same order.)
3. d ≥ 16, p ≤ 2^{128}: conditioning on all but the first d coefficients, which form a residue-field basis; each
   residue class has mass ≤ 1/p + max point mass ≤ 1/p + 1/(σ√(2π)) (layer-cake over superlevel intervals). ✓
   p ≥ 2^{14}: 2^{−14} + 1/(σ√(2π)) ≤ 0.0075993 < 1/128 = 0.0078125 at σ = 52.92, the smaller of the two widths (margin 2.7%). ✓ Sums 2^{−74},
   2^{−124}, 2^{−100}. ✓ (p < 64 ⇒ p + 1 ≤ 2^6 ⇒ j ≥ 6 ⇒ d ≥ 64. ✓) Coverage of all p ≤ 2^{128}: split listed / split
   range 1 / d ∈ {2, 4, 8} range 2 / d ≥ 16 range 3. ✓
4. p > 2^{128}: f ≠ 0 on T; all |f_i| ≤ 1024 except with probability ≤ 2N e^{−1024²/(2·75²)} < 2^{−122}; then
   |n(f)| ≤ ‖f‖^N < 2^{16N}, so ≤ 256 primes above 2^{128}; for a fixed prime ideal, the 16 coefficients of g at exponents
   jN/16 evaluate injectively on products of length-64 blocks (a nonzero difference has norm in Q(ζ_32) at most
   (4·63)^{16} < 2^{128}, and that norm would be divisible by p). ✓ Per-coefficient block-maximum sum ≤ 1/64 + 2/(σ√(2π))
   ≤ 0.030702 < 1/32 = 0.03125 at σ = 52.92. ✓ (1/32)^{16} = 2^{−80}; union over 256·N ideals: 2^{−61}. ✓
   Total δ ≤ 1.024003·10^{−6} + 1.592371·10^{−7} + 2^{−59} < 1.184·10^{−6}. ✓
* **Correction to my frozen file.** Frozen B.4(b) said "I have no rigorous tail for the Gaussian law". Ranges 3 and 4
  are exactly such a tail and I find them correct. Withdrawn.

### §3.5 (final arithmetic) — correct

Numerator = Pr(T ∧ odd scalar collision) − Pr(T ∧ common odd prime ideal) (the second event is inside the first);
listed-prime versions are Pr(A), Pr(C); unlisted primes move each by ≤ δ. Denominator between Pr(T) − Pr(C) − δ and
Pr(T) − Pr(C). `prime_model.py` rerun here (Python 3.10.12): output byte-identical to `prime_model.txt`.

### Remarks that are not errors

* §3 needs only one of my "model ν" assumptions to be dropped: it never uses independence across primes. So the
  pre-filter numbers in section 1 are, subject to this audit, a **theorem about the ideal law** — stronger than my
  frozen claim ("model value with single-prime brackets").
* Scope limits that Astra states and I confirm: ideal real-number normals, not binary64 NumPy output; before every
  rejection test; nothing about the Gram–Schmidt-conditioned law.
* `numerical_crosscheck.py`, `rice_check.py`: outputs identical to the bundled `.txt`. `shear_test.py`: identical
  except the NumPy version line (2.2.6 here, 2.3.5 there), i.e. the streams reproduce across these versions.
* Two independent enumerations of split primes ≤ 10^9 agree: 24,732 (Astra's sieve; my `gmpy2.is_prime` loop).

## 4. What my frozen experiment adds to Astra's note

Astra §4 asks for "a numerical pilot [with] exact denominators and predeclare[d] number of norm passes". The frozen
run is that pilot (40,000 norm passes per q): pre-filter 2.2937% [2.2666, 2.3210] and 2.2673% [2.2405, 2.2944] per
proposal against Astra's proved intervals 2.26638–2.26662% and 2.26583–2.26606%; post-filter 2.2700% [2.1263, 2.4207]
and 2.2875% [2.1432, 2.4388] per norm-passing proposal. The larger-q pre-filter Clopper–Pearson interval starts at 2.266572%, so it
overlaps the proved interval only in 2.26657%–2.26662% (z = 1.96 against the proved upper endpoint). It is one of four
estimates; I read it as agreement but it is the least comfortable of the four. No covariance of the norm pass with parity, refusal or T is detected at |z| ≤ 1.7.

## 5. Corrections log

| # | where | was | now | found by |
|---|---|---|---|---|
| C1 | first prompt (paraphrase); parent note §4, §5 | "3.0226%–3.0230% of proposals before the norm filter" | 3.0226%–3.0230% **among solvable q-unit pairs**; 2.2664%–2.2666% (2.2658%–2.2661%) per proposal | frozen B.2; confirmed against `math-note.md` |
| C2 | `FROZEN_DERIVATION.md` B.2 "flagged discrepancy" | possible disagreement with Astra | no disagreement with Astra's note; paraphrase only | this comparison |
| C3 | `FROZEN_DERIVATION.md` B.3, B.4(a), B.4(c) | joint uniformity proved for one prime ideal, and for two only at 12289; "proof stops" | superseded by math-note §3.1 (audited): any constraint set with W ≤ 2^{1024} | Astra |
| C4 | `FROZEN_DERIVATION.md` B.4(b) | "no rigorous tail for the Gaussian law" | math-note §3.4 ranges 3–4 give one (audited) | Astra |
| C5 | `FROZEN_DERIVATION.md` B.2 status | ν(T) "model value/heuristic" | theorem for the ideal law (Astra §3, audited here by one AI reader); still not a statement about the binary64 program or the filtered law | Astra + audit |
| C6 | math-note §1 corollary | both f and g q-units | one q-unit suffices; without any, solvable pairs with D ≠ 1 exist | frozen A.1, parent |
| C7 | math-note §1 | necessity of N shifts not addressed | N shifts necessary in the worst case, example at (2048, 12289) | frozen A.4, parent (to n = 16) |
| C8 | `RESULTS_AT_FREEZE.md`, P4 paragraph | "D = 1 after 2, 3 or 4 shifts counted from a = 0" | unchanged; note the order is a = 0, 1, 2, 3 (not 0, 1, −1), so the counts are not comparable one-to-one with the parent's "8 with +1, 4 with −1" | this comparison |
| C9 | `FROZEN_DERIVATION.md` C.2 | heuristic sentence on parity coupling | unchanged status: no proof; nothing in either other note addresses the filtered law | — |

Frozen files are left as committed; this table is the record of what in them no longer stands.
