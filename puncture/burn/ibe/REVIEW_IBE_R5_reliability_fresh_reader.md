# Independent review: honest decoding reliability of IB-BP at `ibe-burn-review-r3` (e017a7e)

Reviewer: Devin (AI). This is not a human cryptographic review. Document reviewed: `puncture/burn/ibe/IBE_BURN.md`
sections 2, 3.0 to 3.2, 3.11(e), 4b, 4c and `fail/*.py` at the tag (worktree checked out at
e017a7e83b51aee5fbd8c839474361ae033d023d). Nothing was pushed, no PR was opened, the tag was not moved.

## 0. Summary

- No error was found that invalidates any bound in 4b or 4c. Every step of 4b(c), 4b(d) and the comparison lemma of
  4c(b) follows. Every number in the tables of 4b(e), 4c(c), 4c(d) was reproduced twice: by rerunning the repository
  scripts in a clean directory, and by my own code that does not import them.
- One sentence is wrong: 4b(b), "the minimum-summed-distance rule would use the threshold q + 1". For odd q that
  rule has no single threshold on sum y_t (section 3.2 below). It does not affect any bound.
- One sentence is false after the rows added in 4c(d): "This gains 4.0 to 4.4 bits over Chernoff on every row"
  (three rows gain 3.87 to 3.96).
- The 4c tables round to nearest, so 12 printed exponents are slightly stronger than what the script computes
  (by at most 0.005 bits). 4b(e) truncates correctly except -51.350 (computed -51.3495).
- My own Part 1 bounds, obtained by a different route (exact law of the norm, a local-limit comparison instead of the
  cube/Mills comparison), agree with the repository's to within 0.2 bits on six rows and are 0.7 to 1.3 bits weaker
  on rows D and C, where my worst-case reduction is lossier. Both sets are valid upper bounds under the same premises.

## 1. Order of work, and what was independent

| Step | UTC time | Evidence |
|---|---|---|
| Part 1 scripts and numbers frozen (hashes recorded) | 2026-12-11 23:20:03 | `PART1_FROZEN_AT.txt`, `p1_bounds2_frozen.json`, `p1_table.md` |
| Part 2 material opened (4b(e), 4c, `fail/`) | after 23:20 | |
| Part 2 verdicts recorded | before opening any `REVIEW_*.md` | `PART2_VERDICTS_BEFORE_REVIEWS.txt` |
| The two Astra reviews read | last | |

Two disclosures about the order:
1. What was frozen at 23:20 was the Part 1 code, its numerical output and the table. The prose of section 2 below
   was written afterwards from that work; the thresholds, the noise identity, the independence structure and the
   numbers are those of the frozen files.
2. Item 7 (sections 3.0 to 3.2) has no frozen record. I read 3.0 to 3.2 after I had seen the conclusion of 4c(c), so my
   reading of item 7 is a check of that paragraph, not an independent derivation.

## 2. Part 1: my derivation

Notation: sigma = 1.298280334344292 * 1.17 * sqrt(q) = 4397.3107; M = (q+1)/2 = 4,190,209; floor(q/4) = 2,095,104.
"Centred" means the representative in [-(q-1)/2, (q-1)/2].

### 2.1 Decoder input and thresholds (item 1)

Let y = r h + e1 mod q, u' = Decompress(Compress(y, du)), delta_u = centred(u' - y), eps = e1 + delta_u. For slot j with
key (s1, s2), s1 + s2 h = c mod q, let v0 = trunc(r c + e2) + Encode(m), v' = Decompress(Compress(v0, dv)),
delta_v = centred(v' - v0). Then, since r c - u' s2 = r s1 + r s2 h - (r h + eps) s2 = r s1 - eps s2 mod q,

    w = v' - trunc(u' s2) = Encode(m) + n  (mod q),   n = trunc(X) + e2 + delta_v,   X = r s1 - eps s2 computed over Z.

Checked on full-size random instances in exact integers (`p1_checks.py`).

Compression errors, exhaustive over all q residues: du = 23 nearest: 0. du = 22 nearest: [-1, 1]; low: [-1, 0].
du = 21 nearest: [-2, 2]; low: [-3, 0]. dv = 4: |delta_v| <= 261,888. dv = 3: |delta_v| <= 523,776.

rep = 1, exhaustive over the centred n:
- m = 0: the bit is wrong iff |n| >= 2,095,105.
- m = 1: the bit is wrong iff n <= -2,095,105 or n >= 2,095,104.
- So a wrong bit implies |n| >= 2,095,104 = floor(q/4), and with |e2| <= B, |delta_v| <= Dv:
  |X_k| >= 2,095,104 - B - Dv. Row A, D-nearest, D: 1,833,214. Rows B, B-low: 1,833,215. Row E: 1,571,326. Row F: 1,571,327.

rep = 4, with n_t the four centred noises of a bit (checked on random and boundary cases):
- m = 0: wrong iff sum_t |n_t| >= q - 1.
- m = 1: wrong iff sum_t |n_t| >= q + #{t : n_t < 0}.
- So a wrong bit implies sum_t |n_t| >= q - 1, hence sum_t |X_t| >= q - 1 - 4 (4 + 523,776) = 6,285,296 for row C.

### 2.2 One slot, forward law (item 2)

Independence actually used (and nothing more):
- (I1) s = (s1, s2) is independent of (h, r, e1), hence of (r, eps), because eps is a function of (h, r, e1).
- (I2) Given (h, r), the coordinates eps_j = e1_j + delta_u(t_j + e1_j), t = r h, are independent, each with a law
  determined by the residue t_j. Nothing is assumed about t. r and eps are not independent, and delta_u is not
  independent of e1; neither is needed.
- (I3) e2 and delta_v are not treated as random: delta_v depends on c = s1 + s2 h and therefore on s. Both are
  removed by the worst case in 2.1. The thresholds do not depend on m either, so the bounds hold for every m.

Given (h, r, e1), X_k = <b_k, s> with b_k a signed permutation of (r, -eps), so ||b_k||^2 = V := ||r||^2 + ||eps||^2
for every k, and |b_k|_inf <= g := max(max|r|, max|eps|).

Tail of <b, s>, s ~ D_{Z,sigma}^2048, b in Z^2048 non-zero:
- Chernoff: E exp(t s_i) <= exp(t^2 sigma^2 / 2) (Poisson summation), so P(<b,s> >= T) <= exp(-T^2 / (2 sigma^2 V)).
- Sharper (my route): P(<b,s> = x) is a sum of rho over a coset of the rank-2047 lattice {k : <b,k> = 0}, of
  determinant ||b|| / gcd(b). Poisson summation on that lattice, with rho(Z^2048) >= (sigma sqrt(2 pi))^2048, gives
  P(<b,s> = x) <= (1 + delta) gcd(b) / (sigma ||b|| sqrt(2 pi)) exp(-x^2 / (2 sigma^2 V)), where delta is the Gaussian
  mass of the non-zero points of the dual lattice (the projection of Z^2048 orthogonal to b, minimum distance
  >= 1/||b||). A packing count gives delta <= sum_{k>=1} (2k+3)^2047 exp(-2 pi^2 sigma^2 k^2 / V), below e^-500 for
  V <= 10^5. Summing over x >= T in gcd(b) Z and comparing with the integral:
  P(<b,s> >= T) <= (1 + delta) Qfun((T - g) / (sigma sqrt(V))).
  (For V > 10^5 the code falls back to Chernoff.)

Bound: P(some bit wrong at the slot) <= E min(1, 512 tail(V)), the expectation over the law of V.
- ||r||^2: exact N-fold convolution.
- ||eps||^2 given r: by (I2) a sum of independent terms whose laws range over the finitely many "classes" of residues
  (enumerated exhaustively: 1, 7, 4, 11, 6 and 21 patterns for A/E, B, B-low/F, D-nearest, D, C). Since tail(V) is
  increasing in V, each class may be replaced by a stochastically larger law. I reduce to two laws and take the
  exact maximum over the number of coordinates in each (rep = 1). This is valid for every h and r.
- rep = 4: 256 bits times 16 sign patterns; sum_t eps_t X_(b+256t) = <b, s> with ||b||^2 = ||E r||^2 + ||E eps||^2,
  a sum over 256 independent 4-blocks. All 16 forms are signed permutations of one form (`p2_symcheck.py`), and the
  21 laws of row C are closed under negation, so one form suffices. Per block I use the pointwise supremum of the
  survival functions over the 21^4 tuples, or a Chernoff bound with the supremum moment generating function,
  whichever is smaller. This is lossier than the repository's treatment, which is why my row C figure is weaker.

### 2.3 All k = 4 given distinct slots (item 3)

Given (h, r, e1), the four keys are independent under the forward law and each slot's conditional failure
probability is at most f(V) = min(1, 512 tail(V)) with the same V. Hence P(all four fail) <= E f(V)^4. This is not
the fourth power of the one-slot bound. For rep = 4, (sum over 16 patterns)^4 <= 16^3 sum of fourth powers.

### 2.4 Transfer (item 4)

Fix an admitted master key, the oracle Hs, m and the sender's coins (r, e1, e2_1..e2_4). Then S is fixed and its four
slots are distinct, and F = {for each j, some |X_k| at slot S_j reaches the threshold} is an event in the (c, s) of
those k slots only. The forward bound holds for this fixed h because it is a worst case over t = r h. The premise
gives P_real(F) <= (P_fwd(F) R^k)^(512/513). x -> x^(512/513) is concave and increasing, so Jensen carries the bound
through the average over the coins and over Hs, with P_fwd(F) replaced by its average, which is what 2.2 and 2.3
bound. Needed: the coins and Hs are independent of Hid and of the extraction randomness (honest sender, independent
oracles). Since F does not depend on m, m may be arbitrary, even chosen with knowledge of the keys.

### 2.5 Message loss with erased slots (item 5)

Let L be the set of live slots among S_1..S_4 when the honest ciphertext is decrypted. The message is lost iff no
live slot decodes correctly, i.e. L is empty, or L is non-empty and every slot of L fails. Over the Hid targets, the
extraction coins, Hs and the sender's coins, for any history (it cannot change the keys' law, the coins or Hs):
- P(L non-empty and every live slot fails) <= P(some S_j fails) <= 4 p_1.
- P(|L| = 4 and all fail) <= p_4; in particular with no erasures P(lost) <= p_4.
- Nothing bounds P(L empty); an adversary who can submit ciphertexts addressing the same slots controls it. Nothing
  bounds a probability conditional on a survival event either: the conditional probability is at most 4 p_1 / P(event).
- These are per honest ciphertext. If an adversary may select among n honest ciphertexts, a factor n applies.

### 2.6 Numbers (item 6), log2, from `p1_bounds2.py` (frozen)

| Row | Threshold (>=) | p1 forward, Chernoff | p1 forward, sharp | p4 forward, sharp | p1 real, sharp | p4 real, sharp |
|---|---|---|---|---|---|---|
| A | 1,833,214 | -51.35 | -55.87 | -214.01 | -55.77 | -213.59 |
| B | 1,833,215 | -27.59 | -31.77 | -125.32 | -31.71 | -125.08 |
| B-low | 1,833,215 | -42.98 | -47.41 | -184.05 | -47.32 | -183.69 |
| D-nearest | 1,833,214 | -25.82 | -29.97 | -117.86 | -29.91 | -117.63 |
| D | 1,833,214 | -35.14 | -39.45 | -153.37 | -39.38 | -153.07 |
| E | 1,571,326 | -35.51 | -39.82 | -153.86 | -39.75 | -153.56 |
| F | 1,571,327 | -29.29 | -33.50 | -130.84 | -33.44 | -130.59 |
| C | 6,285,296 (sum of 4) | -37.97 | -42.36 | -158.95 | -42.28 | -158.64 |

Float64 with direct (non-FFT) convolutions; not interval arithmetic.

### 2.7 Security argument (item 7; see the disclosure in section 1)

Decompress appears in 3.0 to 3.2 only inside the slot decryption Decode(v_j - trunc(u s2_i)). G1 needs that map to be
deterministic; G2 and eps_u are about the transmitted symbols of u; the "uses" and G3 treat the decoded bit as an
arbitrary deterministic function of the key; E0 to E3 build Body with Compress only, and the last step uses only
that trunc(b) + Encode(m) is uniform for uniform b, for any dv. So neither the receiver's Decompress rule nor dv
enters any term. du does enter, through eps_u. Correctness is not used in 3.2.

## 3. Part 2: audit of 4b and 4c

Verdicts: H = holds, HC = holds after the stated correction, N = does not follow.

### 3.1 Claims

| Claim | Verdict | Note |
|---|---|---|
| 4b(a) decoder identity | H | Same as 2.1; rerun: identity holds in all 144 encryptions. |
| 4b(b) compression ranges | H | Identical to mine. |
| 4b(b) rep = 1: correct for abs(n) <= 2,095,103; T = 1,833,213 (strict), row B 1,833,214 | H | Mine in ">=" form is T + 1. |
| 4b(b) rep = 4: wrong bit implies sum abs(n_t) >= q - 1, T4 = 6,285,296 | H | Exact conditions in 2.1. |
| 4b(b) the rule is not maximum likelihood; counterexample 4 x 2,095,104 | H | Distances 2,095,104 and 2,095,105 confirmed. |
| 4b(b) "minimum-summed-distance rule would use the threshold q + 1" | N | See 3.2. Not used by any bound. |
| 4b(c) moment generating function of D_{Z,sigma} | H | |
| 4b(c) independence in one coefficient (row A) | H | |
| 4b(c) s independent of (h, r, e1), hence of delta_u | H | |
| 4b(c) compressed u: condition on r, maximum over residues t | H | E[e^(aV)] <= E[e^(a r^2)]^N max_t(...)^N by conditioning on r; r and eps need not be independent. |
| 4b(c) rep = 4: 16 sign patterns, E = sum eps_t y^-t, block norms, 21 laws, 194,481 tuples | H | 21 laws confirmed; all 16 forms are equivalent, so the maximum over patterns is redundant but harmless. |
| 4b(c) k slots: a -> k a | H | |
| 4b(c) power-mean step for rep = 4 | H | |
| 4b(d) transfer, concavity, R^k | H | As 2.4. |
| 4b(d) hashed slot | H | Needs Hs independent of Hid and extraction coins (true in the random-oracle model). |
| 4b(d) live slots: two joint bounds; no conditional bound | H | As 2.5. |
| 4b(d) "m fresh coins" in the definition of honest | H, stronger is true | The bounds hold for every m. |
| 4b(e) table and bullets | H | All numbers reproduced (3.3). |
| 4b(e) "0.098% of residues", second moments 8/3, 1 to 4/3, step 1.998 | H | The bad residues are those next to the 8,191 singleton bins. |
| 4c(a) agreement list | H | |
| 4c(b) Jensen on the cube, Poisson, comparison, Mills, the two relaxations | H | The comparison also holds with ">=" (needed for rep = 4, where the event is ">= T4"). Replacing abs(a)_1 by its maximum is valid because the relaxed bound decreases in T'. |
| 4c(b) "gains 4.0 to 4.4 bits over Chernoff on every row" | HC | Range is 3.87 to 4.37: F-nearest 3.872, C-low 3.883, G 3.964. |
| 4c(c) D_low is the least element of the bin; delta_u in {-1, 0} at du = 22 | H | Also [-3, 0] at du = 21. |
| 4c(c) table: second moments, bounds, eps_u | H | Rounding: see 3.4(iv). |
| 4c(c) (10/16)^1024 = 2^-694.4 | HC | It is 2^-694.35; as an upper bound write 2^-694.3. |
| 4c(c) eps_u values 6/16, 2/3, 10/16, 210/256 | H | Exact maximum bin mass equals the formula of 3.2 in all rows. |
| 4c(c) singleton bins: 8,191; 0.1953% / 0.09774% | H | q = 2 * 2^22 - 8,191. |
| 4c(c) harmful at du = 21 | H | -29.19 against -43.62. |
| 4c(c) security compatibility paragraph | H | As 2.7. My reading only. |
| 4c(c) "estimator rows of 4a unaffected" | not checked | Read only. |
| 4c(d) corrections list and table | H | Except the q + 1 sentence introduced by the first correction. |
| 4c(d) "0.55 bits weaker" | H | 40.122 - 39.576. |
| 4c(e) regression table | H | Rerun: 112 / 448 / 114,688, 0 mismatches, 0 errors, all boundary checks true. |
| 4c(e) "largest abs(X) about 1.0e6 against T of 1.57e6 to 1.83e6" | HC | True for rep = 1 (up to 0.94e6 archived). Row C reaches 1.4e6 per coefficient, and its threshold is 6.29e6 on a sum of four. |

### 3.2 The "q + 1" sentence

With y_t = min(w_t, q - w_t) the circular distance to 0 and d1 the circular distance to M = (q+1)/2:
d1(w) = (q+1)/2 - y if w <= (q-1)/2 and (q-1)/2 - y otherwise. With L = #{t : w_t <= (q-1)/2},

    sum_t d1 = 2 (q - 1) + L - sum_t y_t,   so   sum d1 < sum d0  <=>  sum_t y_t > q - 1 + L/2.

So for odd q the minimum-summed-distance rule is not a threshold rule on sum y_t: the threshold depends on L.

| L | 1 strictly nearer iff sum y >= | tie at sum y = |
|---|---|---|
| 0 | q | q - 1 |
| 1 | q | none |
| 2 | q + 1 | q |
| 3 | q + 1 | none |
| 4 | q + 2 | q + 1 |

"q + 1" is right only for L in {2, 3}, or for L = 4 with ties sent to 1. Correct statement: "the
minimum-summed-distance rule outputs 1 iff sum_t y_t > q - 1 + L/2, L being the number of the four residues in
[0, (q-1)/2]; it is not a single threshold on sum_t y_t". Verified on 204,684 random and boundary cases
(`p2_rep4_rule.py`). The repository's rule (>= q - 1) differs from it only for sums in [q - 1, q + 1], and the
implication used for the bound is unaffected.

### 3.3 Numbers

Full comparison of 43 printed values in `p2_diff.md`. Columns there: text, rerun of the repository script, my code
(`p2_compare.py`, which re-implements the formulas of 4b(c)/4c(b) without importing `fail/`).
- Rerun against the archived JSON: `fail_bound.json` agrees to 9e-12, `fail_mills.json` to 2e-13 (float noise).
- My re-implementation against the rerun: Chernoff values agree to 1e-9; Gaussian-tail values to 5e-3 (different
  grids for the free parameters lambda and b; any value gives a valid bound).
- Keys 101 and 102 regenerated here have the SHA-256 values archived in `extract/refcmp/key_sha256.txt`.

Part 1 (my route) against the repository, log2, after transfer:

| Row | Mine p1 / p4 | Repository formulas p1 / p4 (Gaussian tail) | Difference in p1 |
|---|---|---|---|
| A | -55.77 / -213.59 | -55.57 / -212.88 | mine 0.20 stronger |
| B | -31.71 / -125.08 | -31.61 / -124.68 | mine 0.10 stronger |
| B-low | -47.32 / -183.69 | -47.18 / -183.18 | mine 0.14 stronger |
| D-nearest | -29.91 / -117.63 | -29.77 / -117.07 | mine 0.14 stronger |
| D | -39.38 / -153.07 | -40.12 / -154.65 | mine 0.74 weaker |
| E | -39.75 / -153.56 | -39.58 / -152.92 | mine 0.17 stronger |
| F | -33.44 / -130.59 | -33.31 / -130.11 | mine 0.13 stronger |
| C | -42.28 / -158.64 | -43.62 / -161.79 | mine 1.34 weaker |

Where mine is stronger it is because I use the exact law of V and a shift of max abs(b_i) instead of abs(b)_1 / 2.
Where mine is weaker it is the domination step of 2.2. The four-slot Gaussian-tail value for row C (-161.79) is from
my code; `fail_mills.py` computes only k = 1 for rep = 4 and the document does not print it.
Heuristic column (r h uniform, not a bound): text -56.9 and -51.4; mine -56.96 and -51.56 with the exact law of V.

### 3.4 Findings by category

**(i) Errors**
1. 4b(b): "The minimum-summed-distance rule would use the threshold q + 1." Wrong as stated (3.2). No effect on bounds.
2. 4c(b): "gains 4.0 to 4.4 bits over Chernoff on every row." False for F-nearest, C-low and G. No effect on bounds.

No wrong or unsupported inequality was found in the derivations.

**(ii) Code/text mismatches**
1. `fail_mills.py` rep4 computes k = 1 only. Text and code agree that no four-slot Gaussian figure is given for row C;
   the reader should not infer one from the rep = 1 table.
2. `fail_check.py` and `fail_regress.py` call `extract` with `os.urandom`, so the rms values of 4b(a) (197,959 /
   189,654 / 331,195) and the "largest abs(X)" values are not reproducible; my rerun gave 198,115 / 188,692 / 327,742.
   The checks themselves (identity, 0 errors) reproduce.
3. `fail_regress.py` selects slots from SHAKE-256 of the packed u alone, not Hs(u, H(h)). The text says "a hash of the
   packed u", so this is consistent, but it is not the scheme's Hs.
4. `fail_mills.py` uses sigma (1 + 1e-12) "rounded up"; the Jensen factor decreases in sigma, so there the rounding goes
   the wrong way (relative effect 1e-18, immaterial). `fail_bound.py` uses sigma unrounded.
5. `fail_bound.py` and `fail_mills.py` maximise over the 8 or 16 sign patterns; all are equivalent for the nearest
   rule (not for C-low, whose laws are not closed under negation, where the maximum is needed). Harmless.

**(iii) Assumptions confirmed as needed**
1. The forward law and the Renyi premise of 3.11(e), for an admitted key.
2. chi sampled exactly; r, e1, e2 fresh and independent of keys, Hid, Hs and extraction coins. m need not be.
3. Hs independent of Hid and of the extraction coins.
4. The worst case over residues of r h. Nothing weaker is proved; the uniform-r h figures are heuristics. The whole
   gap between rows A and B (and the choice of the low rule) comes from this worst case, which is attained only at
   the 0.098% of residues next to singleton bins.
5. The rep = 4 decoder as specified in 4b(b) (it is not in section 2).
6. Float64 final sums; no interval arithmetic in the repository scripts or in mine.

**(iv) Presentation defects**
1. 4c(c)/(d) tables round to nearest. Twelve entries are stronger than the computed value: e.g. four-slot
   -152.92 (computed -152.9154), -85.98 (-85.9755), -27.524 (-27.5238), -17.868 (-17.8676). Truncate towards zero as
   the 4b(e) table does (its bullet "-51.350" is computed -51.3495). The same quantity is printed as -39.591 in 4b(e) and -39.592 in 4c(c).
2. (10/16)^1024 = 2^-694.4 should be 2^-694.3.
3. 4c(e) "largest abs(X) about 1.0e6" does not describe row C.
4. Section 2 still leaves Decode, the rep = 4 rule and the Decompress rule unspecified; they are defined only in 4b/4c.
5. 4b's definition of "honest" lists m as a fresh coin; the bounds do not need it.
6. The live-slot bullets could add that the bounds are per ciphertext (a factor n for a choice among n).

## 4. The two Astra reviews (read last)

- R3 (`REVIEW_IBE_R3_reliability_astra63.md`). No disagreement on substance. Two remarks. Its row C bound is stated for a
  decoder "minimizing summed circular distances", which is not the repository's rule (3.2); 4c(a) lists the two figures
  (-39.5 and -39.59) as agreement without saying the decoders differ. Both rules fail only if sum abs(n_t) >= q - 1, so
  the same bound covers both. "All four clear 2^-30" holds for the ternary row only with the Gaussian tail, as R3 says.
- R4 (`REVIEW_IBE_R4_reliability_astra63_699beb7.md`). I agree with findings A to E and with its reading of 3.0 to 3.2.
  My disagreement is with one correction made in response: finding A asked only to remove the maximum-likelihood claim;
  the replacement text added the q + 1 sentence, which is wrong. The other corrections (power mean, live-slot wording,
  Hid in the scope, re-encryption, 47.18, singleton percentages) are correct as made.
- Neither review's checker was available at the tag, so I could not compare code with them.

## 5. What was done

- Derived myself: 2.1 to 2.6 (identity, thresholds, independence structure, tail bounds, k-slot bound, transfer,
  live-slot statement, numbers); the rule of 3.2; the proof check of the comparison lemma of 4c(b).
- Only read: 3.11(e) (premise), 3.0 to 3.2 (item 7, after 4c(c)), section 4a's estimator claim, the two reviews.
- Ran, in a copy of `puncture/burn/ibe` with all archived `fail/*.json` and `*.log` moved away: `fail_bound.py`,
  `fail_mills.py` (all 11 rows recomputed), `fail_check.py`, `fail_regress.py`, with falcon.py at 5145a81,
  `FALCON_PY` set, `SIGMA_MODE=falcon`, keys 101 and 102 regenerated in an empty `KEYDIR`. Python 3.10, numpy 2.2.6.
- Not checked: section 3.11 and the certificates; the hardness assumptions; malicious ciphertexts; the estimator
  rows; interval-arithmetic validation of any figure; the Astra checkers.

## 6. Files

`p1_bounds.py`, `p1_bounds2.py`, `p1_checks.py`, `p1_classes.py` (Part 1; frozen), `p1_bounds2_frozen.json`,
`p1_table.md`, `PART1_FROZEN_AT.txt`; `p2_compare.py`, `p2_compare.json`, `p2_rep4_rule.py`, `p2_symcheck.py`,
`p2_diff.py`, `p2_diff.md`, `PART2_VERDICTS_BEFORE_REVIEWS.txt`. `p2_diff.py` expects the rerun JSON under
`rerun/ibe/fail/`.
