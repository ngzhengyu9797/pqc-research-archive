# M1 — Addendum 1 to PR #3 (after Astra's follow-up review of `02c5b4f`)

2026-12-14. Research only: no parameter adoption, no deployment claim; the Decision-NTRU and ring-LWE assumptions stay
symbolic. Written by one AI session; no human or formal check of this addendum.

**Status of this file.** It corrects and supplements `M1.md`; `M1.md`, `COMPARISON.md`, the frozen files
(`FROZEN_DERIVATION.md`, `RESULTS_AT_FREEZE.md`, the code listed in `CODE_SHA256_AT_FREEZE`, everything under `out/`)
are **not edited**. Where this addendum and `M1.md` differ, the addendum governs. New material: this file,
`addendum/*.py`, `addendum/out/*`, `addendum/astra_input/positions.json` (Astra's position list, copied unchanged). One
existing non-frozen script was changed on request: `lean/run_cmp.sh` (§9).

**Source.** `M1-PR3-independent-review.zip`, directory `M1-follow-up/`; all 32 entries of its `SHA256SUMS` verify. Read:
`review.md`, `README.md`, `Devin-next.txt`, `corrected_model.py`, `statistics_check.py/.txt`, `shear_test.py/.txt`,
`bezout.py` (header) and `bezout.txt`, and of `ideal-index.md` only the CRT section and the fixtures section.
**Not attempted or audited, by instruction:** the index identity D = [R : I] and its proof in `ideal-index.md`, and
`short-shifts.md` with its bounds (a separate reader does that first pass). Disclosure: the whole of `ideal-index.md` was displayed when I opened it to find those two sections, so its identity
and proof passed through my context; I did not check them and nothing here relies on them.

Pins: archive `6d3c93f`; PR head reviewed `02c5b4f`; `openai/math@0a7d702`. Environment for the new scripts: Python
3.10.12, NumPy 2.2.6, SciPy 1.15.3, mpmath 1.3.0, python-flint 0.9.0, gmpy2 2.3.2.

## 0. Verdict per point

"Rerun" = computed here with my own code from my own data or public seeds. "Astra only" = taken from the review, not
reproduced.

| # | Astra's point | Verdict | Basis |
|---|---|---|---|
| 1 | `model.py`: `1 - 1e-60` is 1.0 in binary64, so the skipped-prime allowance never reached the interval library | **Accept.** True as stated; effect on values ≤ 1.5·10⁻¹⁶³ | rerun (`add_model.py`, no prime skipped) |
| 2 | Endpoints must be exported outward | **Accept.** 22 of 40 frozen endpoints sit strictly inside the enclosure; largest move 1.11·10⁻¹⁶; no quoted digit changes | rerun; also equals Astra's `corrected_model.py` on all 20 rows |
| 3 | M1 §0 item 3 gives one per-proposal range for both moduli | **Accept; my error.** 2.2664–2.2666% is the larger q only; the smaller q is 2.2658–2.2661% | rerun |
| 4 | Frozen A.4 lacks a global CRT step | **Accept.** Residues mod p give only "no common prime above p"; explicit non-coprime lifts exist. The N = 2048 example was checked directly and stands | proof in §4; finite check rerun (`add_crt.py`) |
| 5 | Fixed-n Clopper–Pearson on the unconditional totals needs qualification under the stopping rule | **Accept, with a narrower scope than the review's sentence.** Only the "pre-filter (all proposals)" rows are affected; the per-stratum intervals and the z values are valid as they are | rerun (`add_stats.py`); intervals reproduce Astra's |
| 6 | Two different sets of four fixtures | **Accept.** 4 of the 12 P3 fixtures need a = −1; 4 of Astra's 91 extra cases need the combined gcd at a = +1. Disjoint sets, different phenomena | rerun (`add_fixtures.py`) |
| 7 | Keep z = 2.24 as exploratory; symmetric diagnostics; no independence claim | **Accept.** Diagnostics reproduced; one addition (per-stream view) | rerun |
| 8 | M1 §2 rows 2.4–2.5 should cite A.3–A.4 | **Accept.** Rows 2.4 and 2.5 cite "frozen A.4" and "frozen A.5"; correct is A.3 and A.4 | read |
| 9 | Solver-reduction-limit statement is stale | **Accept.** Frozen A.2 says the solver returns iff gcd = 1 "and the reduction does not hit its limit"; the P2/P3 solver has no pass limit | read (`extract/n2048_p2.py`, `p3_setup.py`) |
| 10 | M1 §4 "less than 10⁻⁶" does not follow from 1.024·10⁻⁶ | **Accept the criticism of the sentence; the conclusion itself holds**, and I found a second error of mine nearby (§7) | rerun |
| 11 | `lean/run_cmp.sh`: guard `cd`, initialise the failure flag | **Accept; done.** | edited, failure path tested |

Where I differ from the review: points 5 and 10 (scope and consequence, not the facts), and I do not adopt the figures
4.040·10⁻⁷ and 5.633·10⁻⁷, which come from `short-shifts.md`. No point of the review is rejected.

## 1. The binary64 subtraction before the interval library (`model.py` line 51)

Frozen line: `S = S * iv.mpf([1 - 1e-60, 1])`. Python evaluates `1 - 1e-60` in binary64 first and gets exactly 1.0
(asserted in `add_model.py`), so the factor is the point interval [1, 1]. The comment's allowance for the primes skipped
by `d * log(p) > 200` was therefore not applied. Astra is right, and this is separate from the endpoint rounding of C15.

Size of what was left out: the rule skips 77,687 non-split primes below 10⁶; the smallest skipped Q = p^d has 289
bits; with r ≤ 1024 the total loss is at most 77,687·(1024/Q_min)² < 1.5·10⁻¹⁶³ (exact rational arithmetic). So the
allowance of 10⁻⁶⁰ was itself far too generous, and its omission cannot move any exported digit. The frozen comment
"the factor differs from 1 by < 1e-80" is also correct but was not what the code enforced.

`addendum/add_model.py` avoids the question: it multiplies in every prime below 10⁶ and every split prime below 10⁹
(none skipped), at 256 bits, so no allowance is needed. It is my own rewrite, not Astra's patch. Its 20 exported
intervals are identical, float for float, to those of Astra's `corrected_model.py`, which I ran afterwards.

Not certified by this: mpmath's interval arithmetic, gmpy2's primality test, and the tail lemmas the model rests on.

## 2. Outward endpoint export

The frozen export used `float()`, i.e. round to nearest. `add_model.py` exports the largest binary64 not above the
lower endpoint and the smallest not below the upper one. Against `out/model_1e9.json` (same tail bound):

- 22 of the 40 frozen endpoints (10 quantities × 2 moduli) lie strictly inside the 256-bit enclosure;
- each moves to the neighbouring float; the largest move is 1.11·10⁻¹⁶ (Astra: "at most 1.12·10⁻¹⁶");
- for the degenerate rows (for example the q-unit factor) the frozen printed pair does not contain the true value.

No figure in `M1.md` or `COMPARISON.md` (at most 8 significant digits) changes. C15 of `M1.md` described this as "below
2·10⁻¹⁶ relative"; the measured figure is 1.11·10⁻¹⁶ absolute, and C15 was right not to edit the frozen file but should
not have been filed as a rejected finding: the finding was correct.

## 3. The two modulus-specific ranges (correction to M1 §0 item 3 and §2 row 2.7)

M1 §0 item 3 says "per proposal it is 2.2664%–2.2666%" and "my independent values lie inside both intervals at both q".
The range quoted is Astra's interval at the larger modulus only. Per modulus:

| Quantity (before the norm filter, ideal law) | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| Astra, per proposal (`math-note.md`) | 2.266382%–2.266619% | 2.265825%–2.266062% |
| Mine, per proposal, outward (`add_model.py`, frozen tail) | 2.26650059%–2.26657510% | 2.26594352%–2.26601801% |
| Astra, among solvable q-unit pairs | 3.022633%–3.022953% | 3.022629%–3.022949% |
| Mine, among solvable q-unit pairs, outward | 3.02279083%–3.02289020% | 3.02278649%–3.02288586% |

The two per-proposal ranges do not overlap; the conditional ones nearly coincide because the q-unit factor
(1 − 1/q)^4096 cancels. My interval lies inside Astra's in each of the four cells, so the sentence "inside both
intervals at both q" is true once each q is compared with its own interval. Astra's rows are copied from the note (and
were audited in `COMPARISON.md` §3); mine are rerun.

Kinds of statement, unchanged: Astra's intervals are a theorem for the ideal rounded-Gaussian law (one AI audit); mine
enclose the independent-residue model value. Neither covers the binary64 sampler or the filtered law.

## 4. The global step missing from frozen A.4

**What was wrong.** A.4 fixes residues of f and g at the N roots modulo a split prime p and concludes "(f, g) = R". The
residues show only that no prime ideal above p contains both. A lift can still share a prime above another rational
prime. `add_crt.py` exhibits this on the frozen residues:

- N = 2048, p = 12289: the centred lift has f(1) odd, g(1) even. Adding 12289·x to f keeps every residue mod 12289 and
  makes both even, so the pair lies in the prime above 2: not coprime, although A.4's residue conditions hold.
- n = 8, p = 17 and n = 16, p = 97: of 400 random lifts per shift list, 92–120 are not coprime, 280–308 are.

**The repair (proof).** Let p be completely split, P_0, …, P_{N−1} the primes above it, and a_1, …, a_m integers with
m ≤ N − 1.
1. Choose any nonzero g ∈ R with g ∈ P_0 and g ≡ 1 mod P_i for i ≥ 1 (CRT modulo p).
2. Let Q_1, …, Q_s be the prime ideals containing g and not lying above p (finitely many, since g ≠ 0).
3. By CRT in the Dedekind domain R, for the pairwise coprime ideals P_0, …, P_{N−1}, Q_1, …, Q_s, choose f with
   f ≡ 1 mod P_0, f ≡ −a_i mod P_i (1 ≤ i ≤ m), f ≡ 1 mod P_i (i > m), f ≡ 1 mod Q_j for all j.
4. A prime containing f and g contains g, so it is P_0 or some Q_j; f ≡ 1 there. Hence (f, g) = R.
5. g ∈ P_0 gives p | n(g); f + a_i g ≡ 0 mod P_i gives p | n(f + a_i g). So p divides the gcd over the whole list.

For p ≠ q, adding the primes above q to step 1 (g ≡ 1) and step 3 (f ≡ 1) makes both q-units. This is the argument of
`ideal-index.md` ("The global step missing…"), which I checked line by line and accept; it also gives the statement for
an arbitrary list of at most N − 1 integer shifts, which is stronger than frozen A.4 (consecutive shifts 0..N−2). The
construction says nothing about passing the norm filter.

**What stands.** The explicit examples of A.4 never relied on the gap: `crit.py tight` searches lifts until
gcd(n(g), n(f + (n−1)g)) = 1, which proves (f, g) = R for that lift (`out/crit_tight_{8,16,2048}.json`; N = 2048 not
recomputed here). `add_crt.py` is a finite search over lifts, not an implementation of the CRT construction.

## 5. The stopping rule

**The design.** Each of the 8 streams per modulus stops at its 5,000th norm pass (asserted per stream). Pooled, the
number of passes k = 40,000 is fixed and the number of failures v is negative binomial: v = 1,125,115 (larger q) and
1,132,081 (smaller q).

**What is and is not affected** (my reading of `summ.py`, which differs in scope from the review's sentence):

| Frozen output | Valid as printed? |
|---|---|
| "post-filter (norm pass)" intervals, n = 40,000 | Yes. The passes are 40,000 iid draws from the pass-conditional law |
| "norm fail" intervals | Yes, conditionally on v: given the pass/fail sequence the failures are iid from the fail-conditional law |
| "pass x event" z values, including z = 2.24 and `supp_12289_summary.json` | Yes, for the same reason: two independent binomials given the sequence |
| "pre-filter (all proposals)" intervals, n = k + v | **Not justified as printed**: n is random and determined by the passes |

So I agree with Astra for the last row and for the unconditional totals, and add that the other rows need no relabelling.
The size of the defect is small: the relative standard deviation of n under the rule is 0.49%. Most of the extra width
below comes from the union bound (tail 0.05/6 per endpoint instead of 0.025), not from the stopping rule itself.

**Replacement interval** (Astra's construction, re-implemented): invert the negative-binomial law of v for the pass
probability π (beta quantiles with parameters (k, v+1) and (k, v), tail 0.05/6 each; I checked the inversion against
the negative-binomial cdf, both tails 0.008333); Clopper–Pearson with the same tail for T given pass and T given fail;
range of π t₁ + (1 − π) t₀ over the 8 corners (the function is linear in each variable, so the extremes are at
corners). Coverage at least 95% **per modulus**, under iid proposals; not simultaneous over the two moduli.

| T = q-units, solvable, refused; per raw proposal | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| Counts: among passes; among failures | 908 / 40,000; 25,816 / 1,125,115 | 915 / 40,000; 25,660 / 1,132,081 |
| Point estimate | 2.2937% | 2.2673% |
| Frozen fixed-n interval (to be read as descriptive only) | 2.2666%–2.3210% | 2.2405%–2.2944% |
| Conservative 95% interval under the stopping rule | **2.2551%–2.3330%** | **2.2291%–2.3063%** |
| Ideal-law benchmark (§3, Astra's interval) | 2.26638%–2.26662% | 2.26583%–2.26606% |
| T given norm pass, 95% (unchanged, valid) | 2.126%–2.421% | 2.143%–2.439% |

My endpoints equal Astra's to the digits shown (her 2.2290% is 2.22909% rounded down). Each conservative interval
contains its benchmark. Consequence for an earlier remark of mine: "the larger-q pre-filter estimate sits at the upper
edge of its interval against the model (z ≈ 1.96)" was a statement about the fixed-n interval; under the conservative
interval the benchmark is well inside. The estimate is still 1.2% above the benchmark in relative terms, and I still
read it as agreement, not as evidence either way.

## 6. The 12289 tables: z = 2.24 kept, symmetric diagnostics added

Post-freeze, post-data, descriptive. The only predeclared comparison is pass × {12289 | n(f)}.

| | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| 12289 ∣ n(f): pass vs fail (predeclared) | 15.3275% vs 15.3578%, z = −0.165 | 15.3300% vs 15.3567%, z = −0.145 |
| 12289 ∣ n(g): pass vs fail (not predeclared) | 15.6975% vs 15.2869%, **z = +2.242**, p = 0.0250 | 15.4375% vs 15.3540%, z = +0.455, p = 0.649 |
| Both: pass vs fail | z = −0.307 | z = −0.232 |
| The g row with Bonferroni ×6 (3 events × 2 moduli) | p = 0.150 | 1 |
| Label symmetry among passes: f-only vs g-only | 5,193 vs 5,341, exact p = 0.152 | 5,189 vs 5,232, p = 0.681 |
| Label symmetry among failures: f-only vs g-only | 146,142 vs 145,344, exact p = 0.140 | 146,958 vs 146,928, p = 0.957 |
| Symmetric score (I_f + I_g)/2: pass vs fail | 15.5125% vs 15.3223%, z = 1.463, p = 0.143 | 15.3838% vs 15.3554%, z = 0.219, p = 0.827 |
| Its descriptive 95% interval for pass − fail | −0.065 to +0.445 points | −0.226 to +0.283 points |
| 0 / 1 / 2 hits, pass vs fail, Pearson (2 df) | p = 0.157 | p = 0.900 |
| Per-stream z for the g row (8 streams) | 0.20, 0.83, 0.74, **3.13**, −0.77, 2.19, 0.19, −0.18 | 0.09, −0.08, 0.34, 0.24, −0.65, 0.53, 0.39, 0.42 |

All of Astra's figures reproduce from my tables (`out/supp_12289.jsonl`) with my own code. Two rows are mine: the
label-symmetry test among failures, and the per-stream view. The first shows that at the larger q the failures lean
slightly the other way (more f-only), which is what makes the pass-vs-fail contrast for g reach 2.24 while the
symmetric score reaches only 1.46. The second shows the excess is concentrated in two of eight streams (seeds
2026121403 and 2026121405); under the iid model streams are exchangeable, so this is a description, not a finding.

**Reading.** z = +2.24 for an unplanned comparison stays in the record as an exploratory observation. No symmetric
diagnostic is significant at either modulus. This does **not** show that the norm filter is independent of divisibility
by 12289, and it does not exclude a small symmetric effect: the data allow a shift of the symmetric rate by up to about
+0.45 points (3% relative) at the larger q. I withdraw the sentence in my earlier message that I "read it as chance":
the data do not decide between chance and a small effect. No new streams were drawn, and none should be drawn with the
aim of making the value go away.

**Astra only.** Her regeneration of all 16 streams with a separate implementation (doubled-length FFT, integer
transforms at 12289), matching every per-stream eight-cell table. I did not rerun her `replay.py` / `roots.c`.

## 7. M1 §4: the "less than 10⁻⁶" sentence, and a second error of mine

M1 §4 gives the elementary tail bound 1.024·10⁻⁶ and continues "so even perfect knowledge of the prime distribution
moves the refusal probability by less than 10⁻⁶". Astra is right that 1.024·10⁻⁶ < 10⁻⁶ is false and the sentence gives
no other reason (`add_model.py` records the comparison as False in exact rationals).

The conclusion is nevertheless true, for a reason the sentence omitted: 1.024·10⁻⁶ bounds the relative deficit of the
tail of the non-refusal product, and the refusal probability is that product (about 0.7273) times the q-unit factor.
The frozen enclosure of ν(T) therefore has width 7.4497·10⁻⁷ (larger q) and 7.4479·10⁻⁷ (smaller q), both below 10⁻⁶.
This uses only the frozen all-integers bound.

Independently of `short-shifts.md`, a strict bound on the tail factor itself: integers n ≡ 1 mod 4096 coprime to 105
fall in 48 classes modulo M = 430,080, and Σ_{n ≡ c (M), n > X} n⁻² ≤ 1/(M(X − M)), so
N² Σ_{p > 10⁹ split} p⁻² ≤ 2048²·48/(M(10⁹ − M)) = 4.6832·10⁻⁷ (with the non-split term, exact rationals). With it the
width of ν(T) is 3.41·10⁻⁷ at both moduli.

Astra's 4.040·10⁻⁷ (split tail) and 5.633·10⁻⁷ (total unlisted allowance) are **Astra only**: they are derived in
`short-shifts.md` §5, which I was told not to audit. They are smaller than my 4.68·10⁻⁷ and consistent with it.

**Second error (mine, not raised by Astra).** M1 §4 and corrections-log entry C13 call the figure 3.3·10⁻⁷ a
"Brun–Titchmarsh" bound. `appA.py` obtains it by integrating the Brun–Titchmarsh density, 2N/(B log(B/4096)). Partial
summation with the Brun–Titchmarsh inequality gives twice that, 8192/(B log(B/4096)) = 6.6·10⁻⁷. So 3.3·10⁻⁷ is a size
estimate, not a bound, and C13's "only the elementary and Brun–Titchmarsh figures are bounds" is wrong for the figure
as printed. The corrected Brun–Titchmarsh value is worked by hand here and not otherwise checked. The conclusion of §4
(no usable improvement from ERH; the same gain is available by sieving) is unaffected.

## 8. The two sets of four fixtures

They were distinguished in `COMPARISON.md` §2 but in two separate bullets, without saying they are different sets.

| | Set A | Set B |
|---|---|---|
| Population | the 12 solvable P3 refusals (larger q, P3 seeds, norm-passing) | Astra's 91 extra solvable refusals: 42 at the larger q, 49 at the smaller, from her stream `default_rng([0x50434133, q, 2048])` |
| The four | need the single shift a = −1; a = +1 fails | combined gcd(n(g), n(f), n(f+g)) = 1 although the single-shift gcd(n(g), n(f+g)) > 1 |
| Which | seeds 2026121668 (proposal 3), …762 (8), …768 (36), …896 (47) | larger q positions 45566, 55671; smaller q positions 22170, 32140 |
| What happens at a = +1 | gcd(n(g), n(f+g)) = 12289, and the combined gcd is also 12289 | gcd(n(g), n(f+g)) = 12289, 65537, 557057, 12289; combined gcd 1 |
| The rest | 8 succeed at a = +1 | 82 succeed at single +1, 5 at single −1 (4 + 1) |

Set A is about which single shift works; set B is the per-prime-versus-single-shift distinction of frozen A.5. No
fixture is in both. In all four of set B, gcd(n(f), n(f+g)) = 1, so the mirrored pair would also have worked, and the
single shift −1 works as well; Astra's Gaussian-integer example (norms 221, 170, 325) shows a third term can be needed
in general, which I verified by hand (pairwise gcds 17, 5, 13).

All of this is rerun with my own norm code from the public seeds (`add_fixtures.py`); the recorded gcd of every one of
the 91 positions matches. For the four of set B I also checked, with my own adjugate code, that the unreduced Bézout
pair G = q(a f♯ + c h♯), F = −q(b g♯ + c h♯), h = f + g, satisfies fG − gF = q exactly at N = 2048 (coefficients up to
about 70,500 bits). This replaces "not implemented at N = 2048" in M1 §13 for the unreduced equation only.

**Astra only:** the exact nearest-plane reduction of those four pairs and the residual check in [−1/2, 1/2)
(`bezout.txt`). Neither she nor I ran C0–C3 or setup on them; they are arithmetic checks on selected public fixtures.

The "four selected degree-2048 fixtures" at the end of the review's engineering section are set B's four. The two
timing fixtures in that section (20.5 s vs 3.1 s and 17.0 s vs 2.1 s with verification on) are different again and are
**Astra only**; my own figure (16.4 s vs 1.53 s) was one other fixture with verification off, as M1 §6 says.

## 9. Smaller corrections

- **M1 §2, rows 2.4 and 2.5.** Read "frozen A.3" for the theorem D = 1 ⇔ (f, g) = R and "frozen A.4" for the necessity
  of N shifts. Row 2.5's "proved by construction" now rests on §4 above for the general statement; the N = 2048 example
  is checked directly.
- **Solver reduction limit.** Frozen A.2 says the tower solver returns iff gcd(n(f), n(g)) = 1 "and the reduction does
  not hit its limit". That describes the P1 solver (`extract/n2048.py`, `ReduceLimit`). The P3 generator runs the P2
  solver with exact reduction at every degree and no pass limit (`n2048_p2.py`: "ReduceLimit cannot be raised";
  `p3_setup.py` asserts it). For P2/P3 the statement is: the solver returns iff gcd(n(f), n(g)) = 1. M1 §2 row 2.3
  already says this; the frozen parenthesis is stale and is corrected here, not in the frozen file.
- **`lean/run_cmp.sh`.** The `cd` is now guarded (exit 2 with a message; tested with a missing directory) and `fail=0`
  is set before the loop, so an inherited environment variable can no longer set the exit code. The recorded run is
  unaffected; Comparator was not rerun. This is the only existing file changed by the addendum, and it is not a frozen
  file.

## 10. Corrections log (continues M1 §11)

| # | Where | Was | Is |
|---|---|---|---|
| C17 | `model.py` l. 51 | skipped-prime allowance stated | not applied (binary64); loss ≤ 1.5·10⁻¹⁶³; recomputed without skipping |
| C18 | `out/model_1e9.json`; C15 | endpoints rounded to nearest; finding "rejected" | outward endpoints in `addendum/out/add_model.json`; the finding was correct |
| C19 | M1 §0 item 3, §2 row 2.7 | one per-proposal range for both q | one range per modulus (§3) |
| C20 | frozen A.4; M1 §2 row 2.5 | residues mod p ⇒ (f, g) = R | needs the CRT step of §4 |
| C21 | `summ.py`, pre-filter intervals; my "z ≈ 1.96" remark | fixed-n Clopper–Pearson | descriptive only; conservative intervals in §5 |
| C22 | my reading of z = 2.24 | "chance among six comparisons" | exploratory, undecided (§6) |
| C23 | M1 §4 | "less than 10⁻⁶" from 1.024·10⁻⁶ | true via the width 7.45·10⁻⁷, or the wheel bound 4.68·10⁻⁷ (§7) |
| C24 | M1 §4, C13 | 3.3·10⁻⁷ is a Brun–Titchmarsh bound | a size estimate; the bound is 6.6·10⁻⁷ (§7) |
| C25 | M1 §2 rows 2.4–2.5 | cite A.4, A.5 | cite A.3, A.4 |
| C26 | frozen A.2 | "and the reduction does not hit its limit" | applies to P1 only |
| C27 | M1 §13 | Bézout construction not implemented at N = 2048 | unreduced equation checked on four fixtures (§8) |
| C28 | `lean/run_cmp.sh` | unguarded `cd`, flag not initialised | fixed |

## 11. Reproduction

From `puncture/burn/ibe/m1/session/addendum/`:

```
python3 add_model.py    > out/add_model.json      # 15 s; needs ../out/model_1e9.json
python3 add_stats.py    > out/add_stats.json      # < 1 s; needs ../out/gs_summary.json, ../out/supp_12289.jsonl
python3 add_crt.py      > out/add_crt.json        # 20 s; fixed seed 2026121490
python3 add_fixtures.py > out/add_fixtures.json   # 45 s; needs ../../../extract/p4_refusals, astra_input/positions.json
```

## 12. Unresolved, and not read or checked

- The index identity and the short-shift bounds: not attempted, not audited (instruction).
- Whether the norm filter has a small symmetric effect on divisibility by 12289: open; no proof under the filter exists.
- Astra's 16-stream regeneration, her reduction and residual checks, her timings, her figures 4.040·10⁻⁷ and
  5.633·10⁻⁷: not reproduced.
- The iid assumption behind every interval in §5–§6 concerns the ideal proposal law; the binary64 sampler is not bounded.
- The corrected Brun–Titchmarsh figure in §7 is a hand calculation.
- Comparator was not rerun; no manuscript was read for this addendum.
- No change to generator, sampler, parameters, assumptions or tags; PR #3 stays unmerged.
