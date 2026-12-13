# Concrete hardness review H1: the admitted Decision-NTRU key law and five-sample ring-LWE

Date 2026-12-13. Start commit `29d8269`. Author: Devin (AI). No human cryptographer has read this. Requested by Ng,
scoped by the Astra 6.3 instructions of 2026-12-13.

**Corrected 2026-12-13 (second pass) after Astra 6.3's review of commit `74adc28`;** each correction is marked
"(corrected)" where it applies and listed in the last section. The N = 2048 follow-up is in `FEASIBILITY_N2048.md`.

**Status of every number below.** Nothing here is a security proof or a security level. Both hardness terms of the
section 3.2 theorem, `Adv^dNTRU^x` and `Adv^RLWE^x`, stay symbolic. Estimator outputs are heuristic operation counts
for *unstructured* models; they are not bounds on a distinguishing advantage and are never used as one.

Labels used: **[proved]** derived here with exact arithmetic or a short argument given in full; **[read]** taken
from a pinned source, hypotheses compared by me, proof not re-derived; **[estimator]** heuristic tool output;
**[measured]** finite experiment; **[not checked]**.

## 0. Sources and tools (pinned)

| Item | Pin |
|---|---|
| lattice-estimator | `malb/lattice-estimator` commit `67e4e7d7f658b572128c22698a0fb6226e1e8358` |
| Sage container | `sagemath/sagemath@sha256:310dfe23fc786f3a5a06a7b0387c60201ec79b32c0db941b7624505ee5edb565` (SageMath 10.10) |
| Scripts | `hardness/est.sage`, `hardness/run_est.sh`, `hardness/scale.sage`, `hardness/support_count.py`, `hardness/h_marginal.py` |
| Raw outputs | `hardness/est_67e4e7d.txt` (97 tasks), `hardness/est2048_67e4e7d.txt` (69 tasks; its ML-KEM-768 sweep is used in B3), `hardness/scale_67e4e7d.txt`, `hardness/support_count.txt`, `hardness/h_marginal.json` |
| [SS11] | Stehlé, Steinfeld, "Making NTRU as Secure as Worst-Case Problems over Ideal Lattices", EUROCRYPT 2011. Theorem 3, Lemma 13, Theorem 4 read in full text |
| [PS21] | Pellet-Mary, Stehlé, "On the Hardness of the NTRU Problem", ASIACRYPT 2021, ePrint 2021/821. Abstract and the authors' slides read; **the full paper was not obtained** (ePrint blocked automated download) |
| [DvW21] | Ducas, van Woerden, "NTRU Fatigue: How Stretched is Overstretched?", ASIACRYPT 2021, ePrint 2021/999. Full text read |
| [LPR10], [PRS17] | Lyubashevsky, Peikert, Regev, "On Ideal Lattices and Learning with Errors over Rings"; Peikert, Regev, Stephens-Davidowitz, "Pseudorandomness of Ring-LWE for Any Ring and Modulus", STOC 2017. Theorem statements read |
| [Pei16] | Peikert, "How (Not) to Instantiate Ring-LWE", SCN 2016. Abstract, sections 1 and 4 read |
| [Falcon] | Falcon specification v1.2, section 2.5.1 (key recovery and forgery block sizes) |

Not obtained or not read, so nothing below relies on them: Kirchner–Fouque 2017, Albrecht–Bai–Ducas 2016,
Cheon–Jeong–Lee 2016 (subfield attacks; used only through [DvW21]'s account of them), Cramer–Ducas–Wesolowski and
Pellet-Mary–Hanrot–Stehlé (Ideal-SVP algorithms), the MATZOV report and the papers disputing its dual-attack model.

## Part A. The admitted Decision-NTRU key law

### A1. The law, stage by stage (from the code at `29d8269`)

`extract_e1.keygen_certified(rng)` repeats the following until it returns.

1. **Proposal.** `f`, `g`: 2 x 1024 independent coefficients, each `rint` of a binary64 normal variate with standard
   deviation `1.17 * sqrt(q / 2N)` = 74.843. This is a rounded continuous Gaussian, not Falcon's table-sampled
   discrete Gaussian, and its exact law is that of NumPy's `Generator.normal` in binary64.
2. **Norm rejection.** Reject if binary64 `ntrugen.gs_norm(f, g, q) > 1.17^2 q`. `gs_norm` is the larger of
   `||(f,g)||^2` and the squared norm of `(q f^*/(ff^*+gg^*), q g^*/(ff^*+gg^*))`.
3. **Invertibility.** Reject unless `f` and `g` are both nonzero at all 1024 roots of `x^N + 1` mod `q`. (`g`
   invertible is what makes `h` a unit, so that the comparison law is uniform on `R_q^x`.)
4. **Solver.** Reject if `ntru_solve(f, g)` raises (no `F, G` with `fG - gF = q` found).
5. **Setup.** Run `setup((f, g, F, G))`. It checks C0 (exact NTRU equation), C1 (exact:
   `max(||(f,g)||^2, q^2 mean_j 1/w_j) <= T`, `T` = binary64(1.17^2 q) x (1 - 2^-21) = 11,471,947.36), C2 (binary64
   tree widths) and C3 (centre-error bound). If it raises, go back to 1 with fresh randomness from the same `rng`.
6. **Output.** The state returned by `setup` (its tree is the one extraction uses) and `h = g f^-1 mod q`.

So the output law is `X | S(X)`: the base generator's law conditioned on "setup returns on this platform". `S`
depends on binary64 arithmetic in stages 2 and 5 and on the solver's choice of `(F, G)` in stage 5. The law is
defined by the program, not by a closed formula. `dNTRU^x` is: distinguish `h` under this law from a uniform
element of `R_q^x`.

**Section 3.8's open point is separate.** C1 does not by itself give the per-root condition needed for the claimed
binary64 width bound (solver shifts `(F+cf, G+cg)`). That limits the *sampler* argument. It does not make the key
law ill-defined: the law is whatever `setup` accepts, and the support bound in A2 uses only the `||(f,g)||^2 <= T`
half of C1, which is an exact integer test.

**Measured acceptance rates** (finite; proposal stages only in the second row):

| Measurement | Result |
|---|---|
| `gen_measure_104.json`: candidates reaching setup / refusals / raw proposals | 104 / 0 / 2,009 |
| `h_marginal.py`, 400 keys passing stages 2–3: proposals / norm rejections / invertibility rejections | 6,061 / 5,661 / 0 |

### A2. Support count [proved]; re-derivation of Astra's observation

Every admitted key has `||(f,g)||^2 <= T`, so `||(f,g)||_2 < 3387.1`. Unit cubes centred on the integer points of
that ball are disjoint and lie in the ball of radius `3387.1 + sqrt(2048)/2 < 3410` in dimension 2048. `h` is a
function of `(f, g)`. Hence

    |supp(h)| <= vol(B_2048(3410)) = pi^1024 3410^2048 / 1024!  <  (22/7)^1024 3410^2048 / 1024!

and `|R_q^x| = (q-1)^1024` because `x^N + 1` splits completely mod `q`. `support_count.py` compares the two as
exact integers:

    |supp(h)| / |R_q^x| < 2^-6593        (this bound does not give 2^-6594)

I agree with Astra's figure.

**Sharper counts (added in the second pass; proposed by Astra, re-derived in `support_count.py`).**
- *Rotations.* For an integer pair `(f, g)` in the ball with `f` a unit mod `q`, the 2,048 pairs `(x^j f, x^j g)`,
  `0 <= j < 2048`, have the same norm and the same `h`, and are distinct (`f != 0` in a domain). So every public
  key has at least 2,048 preimages among the integer points of the ball, admitted or not, and the ratio is below
  `2^-6604` (exact; not `2^-6605`).
- *Maximum entropy.* Let `X` be uniform on the `M` integer points with `|X|^2 <= 11,471,948` and `U` uniform on the
  unit cube, independent. `X + U` has a density of entropy `ln M` and second moment at most `11,471,948 + d/12`,
  `d = 2048`; the Gaussian maximises entropy at a given second moment, so `M <= (2 pi e (11,471,948/d + 1/12))^(d/2)`.
  With rational upper bounds for `pi` and `e` and the rotation factor: ratio below **`2^-6618`** (exact; not
  `2^-6619`).

Consequences:

- The statistical distance between the admitted law and the uniform unit is at least `1 - 2^-6593`. **No
  statistical argument can support `dNTRU^x` for this generator**; it is a purely computational assumption.
- It is not an attack. The unbounded distinguisher "is `h` in the support?" needs a membership test. (corrected)
  I wrote that membership "is the key-recovery problem"; that equivalence is not established. What holds: the
  only test I know starts by finding a short pair `(f, g)` with `g = hf`, which is at least as hard as the
  lattice problem of A4 as far as known algorithms go; and a short pair alone does not prove membership, because
  the pair must also pass stages 2 to 5 (the `gs_norm` half, the solver, C2, C3). Conversely, a distinguisher need
  not decide membership at all. So the count neither gives nor excludes an efficient distinguisher. The support is also far too large to enumerate (the bound still allows up to `2^16959` keys, and the proposal has
  roughly 2048 x 8.3 bits of entropy; the second figure is a heuristic, not a proved lower bound).
- The same count applies to every small-secret NTRU scheme, Falcon and NTRU-HPS included; it is a property of
  the regime, not a defect peculiar to this generator.

### A3. Published hardness results and which hypotheses hold

| Result | What it gives | Hypotheses | Here |
|---|---|---|---|
| [SS11] Theorem 3 | `h` within `2^3n q^-floor(eps n)` of uniform on `R_q^x` | `n` power of 2, `x^n+1` splits mod prime `q`: **hold**. `sigma >= 2n sqrt(ln(8nq)) q^(1/2+2 eps)`; secrets from a discrete Gaussian restricted to units | **Fails.** `sigma` = 74.8 against more than `2.9 x 10^7`, a factor above `3.9 x 10^5`. A2 shows the conclusion is false here, not merely unproved |
| [SS11] Theorem 4 | IND-CPA of their NTRUEncrypt from Ideal-SVP | the same wide `sigma`, plus `q^(1/2-eps)` larger than a polynomial in `n` | **Fails** (same reason) |
| [PS21] | search-NTRU from worst-case approx-SVP over ideals (and average-case over ideals); decision-NTRU from a search variant | specific instance distributions, built by the reduction; gap parameters polynomial | **Not applicable as stated.** The distributions are not the Falcon-style law, let alone `X \| S(X)`. The paper also notes NTRU reduces *to* ring-LWE, which is an upper bound on its hardness. Full paper not read |
| [DvW21] | concrete model of when dense-sublattice discovery beats key recovery; fatigue point `q ≈ 0.004 n^2.484` for **ternary** secrets | matrix/circulant NTRU, secrets of fixed small variance | **Regime checked, estimate not transferable.** See A4 |

No published theorem gives hardness of Decision-NTRU for small secrets at `sigma ≈ 1.17 sqrt(q/2N)`. The assumption
used here is of the same kind as the one Falcon makes for its public key, with three differences that no source
covers: `q = 8,380,417` instead of 12,289 (same ratio of secret norm to `sqrt(q)`), rounded-Gaussian proposals,
and the extra conditioning on `S`.

### A4. Known attack routes [estimator], and what each one is

`est.sage` runs `NTRU.estimate` (which includes the [DvW21] dense-sublattice model) on `n = 1024`, `q = 8,380,417`,
`f, g` discrete Gaussian of `sigma` = 74.843, circulant type. The conditioning of A1 is **not** modelled.

| Row | uSVP beta | BDD beta (MATZOV model) | dense sublattice | core-SVP 0.292 / 0.265 x (uSVP beta) |
|---|---|---|---|---|
| IB-BP master key | 975 | 954 | none reported (see note) | 284.7 / 258.4 |
| Falcon-1024 parameters, same model | 974 | 954 | none reported | 284.4 / 258.1 |
| Falcon-512 parameters, same model | 483 | 463 | none reported | 141.0 / 128.0 |

- **Dense-sublattice column (corrected).** I wrote "not below beta 2048". The estimator's `primal_dsd` evaluates
  its success-probability model for block sizes 2 to `n - 1` (so up to 1,023 here), found none with probability
  above `10^-7`, and then returns the lattice dimension (2,048, or 1,024) as a **fallback value** with an infinite
  cost. So: the model reports no dense-sublattice event for block sizes up to 1,023; block sizes above that were
  not evaluated; the printed 2,048 is not a result.
- **Scale check.** The secret has norm about `1.17 sqrt(q)` and the Gaussian-heuristic length of the NTRU lattice
  is `sqrt(2N q / 2 pi e)`; the ratio (9.36) does not depend on `q`. That is why the IB-BP row equals the
  Falcon-1024 row. It is also why the key is not overstretched: the [DvW21] figure `0.004 n^2.484 ≈ 1.2 x 10^5`
  is below `q`, but it is for ternary secrets, where `q` grows against a fixed secret norm.
- **Calibration.** [Falcon] reports key-recovery block sizes 458 and 936 with its own success condition; this
  estimator gives 483 and 975 for the same parameters. The two models differ by about 4%; I did not reconcile them.
- **What these numbers are.** Costs of *key recovery*. The cheapest known *distinguisher* I can name is the same
  computation (find a lattice vector shorter than the Gaussian heuristic predicts). I know of no distinguisher
  that is cheaper than key recovery in this regime, and no proof that there is none.
- **Not the same problem:** *forgery* (producing a short preimage for an identity without the master key) is an
  approximate-CVP/SIS question about the extraction width; it bounds a different term and is not estimated here.
  *Sampler correctness* and *certificate validity* (sections 3.3–3.11) are statements about the trapdoor holder
  and say nothing about `dNTRU^x`.

**Low-order statistics [measured].** `h_marginal.py`: 400 keys passing stages 2–3 (solver and setup not run), so
409,600 NTT coordinates and as many coefficients of `h`. Chi-square against uniform in 16, 256 and 4,096 bins,
quadratic-residue balance, and adjacent-coordinate correlation: all nine statistics within 1.8 standard
deviations. This rules out a gross one-coordinate bias and nothing else. It is not evidence of pseudorandomness.

### A5. What 0 refusals in 104 says

- **Supports:** the refusal probability `p` of stage 5 is below 2.84% at one-sided 95% confidence, on this
  platform, for this generator revision. So key generation is practical, and `X | S(X)` is within statistical
  distance `p` of the base law `X`.
- **Consequence for hardness:** for any distinguisher, `Adv(X | S) <= Adv(X) + p`-type transfers carry an additive
  `p`. With `p` only known to be below `2^-5.1`, the transfer is useless as a cryptographic statement. So
  `dNTRU^x` has to be assumed for the conditioned law directly; it cannot be inherited from the unconditioned one.
- **Does not establish:** that `p` is negligible, that no key class is refused systematically, that `S` is
  independent of any property of `h` an attacker could test, or anything on another platform. 104 samples cannot
  show any of these. Whether `S` correlates with `h` is open; the one heuristic comfort is that `S` is computed
  from `(f, g, F, G)`, and testing it from `h` appears to need the key.

### A6. Part A conclusion

`dNTRU^x` is a plausible, unproved, non-standard computational assumption. Plausible: same geometric regime as
Falcon-1024, no dense-sublattice event reported by the [DvW21] model for block sizes up to 1,023, key-recovery block size
about 950–975. Unproved
and non-standard: no reduction applies, the law is statistically far from uniform, and the conditioning on `S`
and the rounded-Gaussian proposal are specific to this code. It stays symbolic.

## Part B. Five-sample ring-LWE

### B1. The exact assumption

`R_q = Z_q[x]/(x^1024 + 1)`, `q = 8,380,417`. Samples `(a_k, r a_k + e_k)`, `k = 0..4`, one shared `r`, with
`r, e_0..e_4` having i.i.d. coefficients from `chi`; `a_0` uniform on `R_q^x`, `a_1..a_4` uniform on `R_q`; against
`(a_k, U_k)`. Section 3.2 converts the unit conditioning at a factor `1/(1 - delta_unit)` = 1.000123. `chi` is one
of: uniform on `{-1,0,1}` (variance 2/3), centred binomial of variance 1, centred binomial of variance 2.
As plain LWE this is `n = 1024` with **`m = 5120`** scalar samples and secret distributed as the error.

### B2. The sample-count limitation, resolved

The shipped dual-hybrid optimiser calls `MATZOV.cost` without `m`, and `cost` then sets `m = params.n`. `est.sage`
subclasses it (`DH`) so that `m` is passed explicitly, and runs `m` in {768, 896, 1024, 1152, 1280, 1536, 2048,
3072, 5120}. The printed `m=` field confirms the value used in each task. With `m` passed, the estimator uses
exactly `m` samples, so **forcing** more makes the attack worse; an attacker may discard samples, so the relevant
figure is the minimum over `m <= 5120`.

log2 rop, dual-hybrid, MATZOV cost model [estimator]:

| chi \ m | 768 | 896 | 1024 | 1152 | 1280 | 1536 | 2048 | 5120 | min |
|---|---|---|---|---|---|---|---|---|---|
| ternary | 137.95 | **136.84** | 137.03 | 137.86 | 139.68 | 144.38 | 157.81 | 267.00 | 136.84 |
| variance 1 | 142.70 | 141.06 | **141.04** | 141.94 | 143.56 | 148.19 | 161.72 | 272.76 | 141.04 |
| variance 2 | 151.37 | 148.82 | **148.46** | 149.09 | 150.57 | 154.85 | 168.31 | 282.38 | 148.46 |

**Effective sample counts.** The optimum is between about 900 and 1,100 for every attack the estimator reports:
dual-hybrid 896–1024; uSVP uses `d - n - 1` = 927, 957, 977 samples; BDD 928 to 1,031 depending on row and cost model; plain dual 996, 1,019,
**1,062**. So the second ring sample is used only marginally (variance-2 row), and samples three to five are not
used by any lattice attack in these models. The earlier section 4a figures (dual-hybrid at `m = 1024`) were
therefore within 0.2 bits of the optimum; that is now a checked statement instead of an accident of the default.
Step size is coarse (128); the true minimum over all `m` could be slightly lower than the table.

**Attacks that want many samples.** BKW: `2^234` to `2^271` operations and at least `2^219` samples in the estimator's
model; unavailable with 5,120. Arora–Ge: the estimator reports no finite cost at this sample count.

### B3. Comparison with ML-KEM under one convention [estimator]

Same tool, same commit. (corrected) Each entry is the lowest figure over usvp, bdd, bdd-hybrid, plain dual, and
dual-hybrid **minimised over the sample counts that were run**. The first version took ML-KEM-768's dual-hybrid at
`m = 768` although the sweep already contained a cheaper `m = 640`; the sweep was then refined (512, 576, 640, 704,
768; `est2048_67e4e7d.txt`). The IB-BP quantum column has no sweep (dual-hybrid at `m = 1024` only). "ADPS16" is the
core-SVP convention `2^(0.292 beta)` classical and `2^(0.265 beta)` quantum with no polynomial factors; "MATZOV"
is the estimator's default gate-count model for sieving.

| Row | uSVP beta | min beta over usvp/bdd/dual-hybrid | ADPS16 classical: lowest log2 rop | ADPS16 quantum: lowest | MATZOV: lowest |
|---|---|---|---|---|---|
| IB-BP ternary | 387 | 372 | 110.8 | 100.8 | 136.8 |
| IB-BP variance 1 (row A) | 400 | 387 | 114.9 | 104.7 | 141.0 |
| IB-BP variance 2 | 424 | 414 | 122.6 | 111.6 | 148.0 (bdd) |
| ML-KEM-512 | 406 | 387 | 115.5 | 106.0 | 139.7 |
| **ML-KEM-768** | 624 | 586 | 173.45 (m = 640, 704) | 159.70 (m = 704) | 195.24 (m = 640) |
| ML-KEM-1024 | 874 | 823 | 241.8 | 221.4 | 262.0 |

**Finding.** Under every convention tried, the three IB-BP rows sit at the ML-KEM-512 level and **47.2 to 62.6 bits
below reusable ML-KEM-768** (row A: 114.94 against 173.45, 104.70 against 159.70, 141.04 against 195.24, so 54.2
to 58.5). ML-KEM-512 and ML-KEM-1024 were not swept and use `m = n`. The reference row A is
within one bit of ML-KEM-512. The cause is the modulus: `q = 2^23` against 3,329 at a comparable dimension and
the same narrow noise.

The baseline of section 0 is ML-KEM-768. On this axis IB-BP at `N = 1024` does not meet it.

(corrected) This makes ring-LWE the weakest **estimated** component. It does not show which assumption is weaker:
the Decision-NTRU distinguishing problem for the admitted law has only key-recovery estimates and is not
characterised well enough to rank.

### B4. Cost models, memory, uncertainty

- **rop** is the estimator's operation count. Under ADPS16 it is `2^(0.292 beta)` (or 0.265) and nothing else;
  under MATZOV it is a gate count for list-decoding sieves including polynomial factors. They are different units
  and differ by about 26 bits here.
- **Quantum.** Only the ADPS16 exponent 0.265 was run. It assumes Grover-type speed-ups in sieving with free
  quantum-accessible memory; newer exponents (0.257) and realistic quantum cost models were not evaluated.
- **Memory.** Every figure assumes free random-access memory. A sieve at `beta` = 387 stores about
  `2^(0.2075 x 387)` ≈ `2^80` vectors; at `beta` = 589, `2^122`. The estimator printed a memory field only for the
  plain dual and BKW rows. No memory-cost adjustment was applied to any row.
- **Dual-hybrid.** Its model is disputed in the literature (not read here). The BDD and uSVP figures do not depend
  on it: BDD, ADPS16 classical: 113.9 / 117.6 / 124.5; ML-KEM-768: 183.1.
- **The Kyber cost model** in the estimator failed on dual-hybrid (`short_vectors() got an unexpected keyword
  argument 'sieve_dim'`); its other lines are in the raw output and are not used above.
- **Spread.** Across the conventions the same parameter row ranges over about 36 bits (100.8 to 136.8 for
  ternary). The ranking of rows and the gap to ML-KEM-768 are stable; absolute values are not.

### B5. Ring-specific results: what is evidence about the actual ring and what is a proxy

| Statement | Kind | Applies to the five-sample instance? |
|---|---|---|
| [LPR10] search-to-decision and worst-case reduction for cyclotomic rings, `q ≡ 1 mod 2N` | [read] quantum reduction from approx-SVP on ideal lattices | **Ring and modulus match** (`q - 1` = `2^13 x 1023`, so `q ≡ 1 mod 2048`). **Error does not:** it needs Gaussian error of width `alpha q >= omega(sqrt(log n))` (elliptical, with a growth factor in the number of samples). Ternary and centred-binomial errors of variance at most 2 are discrete, bounded and narrower |
| [PRS17] Theorem 6.2 / Corollary 6.3, decision ring-LWE for any ring and modulus | [read] as above, without the splitting requirement | Same mismatch in the error law and width |
| Secret from the error distribution (normal form) | [read] standard transformation in [LPR10] | Matches the form used; costs one sample in the reduction |
| [Pei16]: the known ring-LWE attacks exploit error that is too narrow *relative to the ring* in non-dual form in particular rings | [read] | Power-of-two cyclotomics are not among the broken instantiations; there the dual and non-dual forms differ by a scaling. No statement about bounded errors of variance 1 |
| Plain-LWE estimator figures of B2–B3 | [estimator] | **Proxy only.** They ignore the ring |
| Ideal-SVP algorithms for cyclotomic fields | [not checked] | Concern the worst-case problem at large approximation factors, not ring-LWE at these parameters; not reviewed |

So: no theorem covers the exact instance, for two independent reasons (error law, and five samples being fine
only in the estimator sense). The evidence for the actual ring distribution is the absence, in the sources read,
of an attack on power-of-two-cyclotomic ring-LWE that beats the unstructured estimate. That is the same evidential
basis as ML-KEM and ML-DSA have for their module assumptions, with one difference in ML-KEM's favour: this
construction uses rank 1 (pure ring), the most structured case. ML-DSA's use of the same `q` with narrow secrets
is some comfort about the modulus, none about rank 1.

## Part C. Recommendation

1. **`N = 1024`, `q = 8,380,417` remains a credible research vehicle** for the proof, sampler and reliability work
   already done: nothing found here breaks it, and its plain-LWE proxy is level with ML-KEM-512.
2. **It is not a credible route to "like Kyber-768 or better"** on the ring-LWE side: 47.2 to 62.6 bits below
   ML-KEM-768 under every convention (54.2 to 58.5 for row A). The NTRU key-recovery estimate is not the bottleneck
   (block size about 950–975); the NTRU distinguishing problem is not estimated.
3. **A larger dimension or a module construction deserves investigation.** `scale.sage` (exploratory, plain-LWE,
   `q` scaled roughly with `N`; no trapdoor, failure or size analysis exists for any of these rows):

   | n | log2 q | variance-1 uSVP beta | core-SVP classical / quantum |
   |---|---|---|---|
   | 1024 | 23 | 400 | 116.8 / 106.0 |
   | 1536 | 23 / 24 | 675 / 642 | 197.1 / 187.5 and 178.9 / 170.1 |
   | 2048 | 24 / 25 | 920 / 877 | 268.6 / 256.1 and 243.8 / 232.4 |

   - `n = 1536` would match ML-KEM-768 (624). It is not a power of two: it needs either a module-NTRU trapdoor of
     rank 3 over degree 512, or a ring `x^1536 - x^768 + 1`; neither has a sampler analysis here, and sections
     3.3–3.11 would have to be redone.
   - `n = 2048` keeps the present ring family and the Falcon-tree machinery, lands near ML-KEM-1024, and roughly
     doubles every size and the extraction time.
   - **Lowering `q` at `N = 1024`** is the third lever and is not explored here: it is limited by the extraction
     width and the decoding bound of section 4b.
4. I recommend deciding between these before more work is spent on compression rows at `N = 1024`.

## Limitations

- AI review only. No estimator figure is a bound; no hardness term is quantified.
- [PS21] full text not read; subfield-attack and Ideal-SVP papers not read; dual-attack dispute not reviewed.
- The estimator's NTRU and LWE models take i.i.d. Gaussian or the stated secrets; the rounded-Gaussian proposal,
  the norm rejection and the conditioning on `S` are not modelled.
- Only one estimator and one commit. No second tool, no independent re-implementation of any cost formula.
- `m` grid step 128; `scale.sage` rows are sizing guesses.
- `h_marginal.py` omits stages 4–5 of the generator.
- Hybrid/combinatorial attacks on the ternary row beyond the estimator's `bdd_mitm_hybrid` (about `2^200`) were
  not examined.

## Corrections made in the second pass (2026-12-13), all raised by Astra 6.3 and confirmed by me

1. B3: ML-KEM-768 now uses its minimum over the sample sweep (173.45 / 159.70 / 195.24 instead of 174.3 / 160.0 /
   196.4). Gap 47.2–62.6 bits (was "48 to 64"); row A 54.2–58.5 (was "55 to 59"). Astra's quantum figure was
   160.03; the refined sweep gives 159.70 at `m = 704`.
2. A2: support membership is not shown equivalent to key recovery.
3. A4: the dense-sublattice "2048" is the estimator's fallback, and block sizes above `n - 1` were not evaluated.
4. B3 / Part C: ring-LWE is the weakest *estimated* component only.
5. A2: sharper support counts `2^-6604` and `2^-6618` added.
