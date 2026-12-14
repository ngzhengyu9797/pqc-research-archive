# IB-BP at N = 2048: pilot P3 — reliability correction, interval bounds, setup exception, sampler composition

2026-12-14. Starts from `e6b1cb2` (P2 plus its reader corrections). Exploratory: **no N = 2048 parameter is adopted;
N = 1024 row A remains the reference.** One AI author; no human review. Decision-NTRU (for the admitted key law) and
five-sample ring-LWE remain symbolic assumptions; nothing here is a security, constant-time or deployment claim.
Tags `ibe-n2048-pilot-p1` (`21dc98d`) and `ibe-n2048-pilot-p2` (`6e76d45`) are not moved. `n2048.py`, `n2048_p2.py`,
`tree_cert.py`, `centre_cert.py`, `extract_e1.py`, `samplerz_c.py`, `cert_c1.py` are not edited.

Kinds of statement used below: **proved** (short argument given here; mine, unreviewed), **interval** (upper endpoint
of an mpmath interval computation), **certificate** (output of a per-key or per-call certificate program), **finite**
(a run; says nothing beyond the inputs run), **premise** (taken from elsewhere, not re-proved here).

Reproduce (falcon.py at `5145a81`):

    python3 fail/fail_2048_iv.py                                             # section 1 (about 90 s)
    cd extract; export FALCON_PY=...; unset KEYDIR
    Q2048=q KEYDIR2048=dir python3 p3_solvable.py 1                          # section 2
    Q2048=q KEYDIR2048=dir python3 p3_even.py 1                              # section 3
    Q2048=q KEYDIR2048=dir python3 p3_setup.py equiv name                    # section 3 (extract/p3_logs/equiv.sh)
    python3 cert_c1.py 128 128 16; python3 p3_budget.py                      # section 4
    Q2048=q KEYDIR2048=dir python3 p3_replay.py name                         # section 4
    Q2048=16760833 KEYDIR2048=dir python3 p3_setup.py first seed             # section 5 (not yet run at this pin)

## 1. Configuration 3: the worst-case shift is 4N (correction of P1 §9 and P2 §4)

**Error in P2 (mine; the P2 reader agreed with it).** For repetition 2 the Gaussian comparison needs |a|₁ for
a = w ± Jw, where w = (r, e₁) has 2N coefficients in {−2..2} and J is the signed shift by N/2 on each block. P2
used |a|₁ ≤ 2|w|₁ ≤ 8N and stated that Astra's T′ = T − 2N "is not justified". That statement was wrong.

**Proved (Astra 6.3's argument, checked).** J sends the coefficient pair (x, y) = (w_i, w_{i+N/2}) of a block to
(−y, x). So the two coordinates of w ± Jw on that pair are x ∓ y and y ± x, with absolute values |x − y| and |x + y|
in some order, and |x + y| + |x − y| = 2·max(|x|, |y|) ≤ 4. The 2N coordinates form N such pairs, hence
‖w ± Jw‖₁ ≤ 4N and T′ = T − 2N for repetition 2 as well as repetition 1. (All 25 pairs are also checked by
enumeration in `fail_2048_iv.py`.) The same pair argument gives |x + y| + |x − y| ≤ 2(x² + y²) for integers, so
‖w ± Jw‖₁ ≤ 2V.

**Interval recomputation (`fail/fail_2048_iv.py`, independent of the binary64 `fail_2048_k.py`).** The law of
V = |r|² + |e₁|² is taken exactly from the integer coefficients of (3 + 4z + z⁴)^4096 (their sum is asserted equal to
8^4096). Bound: Σ_v P(V = v)·min(1, g(v))^k with g the Gaussian comparison bound of IBE_BURN.md 4c(b) (n = 4096,
J = 2N/(24σ²), T′ = T − |a|₁/2), all in 160-bit interval arithmetic; σ = η·1.17·√q with η = 1.298280334344292 as a
decimal. Transfer (B_k R^k)^(512/513) with R per extraction read from `pilot_budget.json` (binary64; §4's interval endpoint is
4·10⁻²⁴ larger in ln R, covered by the 10⁻⁹ the script adds to every printed endpoint). log2, upper endpoints, after transfer:

| Config | k | Chernoff per V | Gaussian tail, worst-case shift 2N | Gaussian tail, V-dependent shift |
|---|---|---|---|---|
| 1 | 1 | −35.669 | −39.842 | −39.900 |
| 1 | 4 | −139.844 | −156.460 | −156.683 |
| 2 | 1 | −51.672 | −56.045 | −56.113 |
| 2 | 4 | −201.587 | −218.985 | −219.238 |
| 3 | 1 | −34.671 | −38.844 | −38.878 |
| 3 | 4 | −135.852 | −152.468 | −152.594 |

(Figures are truncated toward zero from `fail_2048_iv.json`.) "V-dependent shift" uses |a|₁ ≤ min(v, √(2N·v), 4N)
for repetition 1 and min(2v, √(2N·2v), 4N) for repetition 2. "Chernoff per V" optimises λ for each v, which is why
it is slightly below the single-λ Chernoff figures −139.786, −201.511, −135.793 of P2 (those stand).

- Astra's −156.39, −218.90, −152.40 (linearised form, shift 2N) are valid bounds for all three configurations. The
  binary64 linearised figure for configuration 3 is now −152.408 (`fail_2048_k.py`, corrected); P2's −151.95 is
  superseded, it was a valid but weaker bound.
- Astra's conservative variable-shift figures −39.900, −56.113, −38.878 and −156.683, −219.238, −152.594 are
  reproduced as interval upper endpoints.
- **Not reproduced:** Astra's further refinement (−156.906, −219.496, −152.910). I have not seen its derivation and
  do not use it.

Scope: honest senders, forward law, then the transfer; conditional on the §4 premises. Not a security statement, and
no finite run supports events this rare.

## 2. P2 solver success is not NTRU solvability (correction of P2 §1 and IBE_BURN.md §4g)

P2 §1 said the admitted law is the proposal law "conditioned on solvability". That is wrong as a description.
The P2 solver (falcon.py `ntru_solve`) descends to degree 1 and raises `ValueError` unless the two absolute norms
are coprime: gcd(N(f), N(g)) = 1. For f invertible mod q the equation f G − g F = q is solvable iff (f, g) = R
(P2 §1(i)), i.e. iff f and g share no prime **ideal**. gcd(N(f), N(g)) = 1 implies that, but not conversely: f and g
may lie in different prime ideals above the same rational prime.

**Constructed input (`extract/p3_solvable.py`; not a draw of the proposal law).** 5R ⊂ P₁ = (5, x^1024 − 2) and
P₂ = (5, x^1024 + 2). Proposal-law draws f, g are moved by at most 2 per coefficient in the low half so that f ∈ P₁
and g ∈ P₂. Result at both moduli (finite; exact integers):

| q | norm, f and g invertible | gcd(N(f), N(g)) | P2 solver | exact solution (tower stopped at Z[i], Euclid in Z[i]) | setup |
|---|---|---|---|---|---|
| 16,760,833 | pass | 5^1024 | refused ("gcd") | f G − g F = q, residual in [−1/2, 1/2) | C0–C3 pass, C3 2^−24.453 |
| 8,380,417 | pass | 5^1024 | refused ("gcd") | same | C0–C3 pass, C3 2^−23.118 |

So the admitted law is conditioned on the **concrete predicate "the P2 solver returns"** — norm test, f and g
invertible mod q, gcd(N(f), N(g)) = 1 — and then on setup. It is a strictly smaller event than solvability. The
uniqueness statement of P2 §1 is unaffected: when the solver returns, (F, G) is the unique reduced solution. How
much proposal mass lies in "solvable but refused" is not estimated; P2's fresh trials logged 8 "gcd" refusals in
959 proposals, and those logs do not distinguish the two cases. The Decision-NTRU assumption is for the law with the
concrete predicate.

## 3. Setup exception on inputs with exact zeros (`centre_cert.cabs_hi`)

**Reproduced (`extract/p3_even.py`).** f(x) = f′(x²), g(x) = g′(x²) (even powers only), passing the norm and
invertibility tests, solved by the P2 solver (F, G then also have only even powers). At both moduli the unmodified
setup raises `mpmath.libmp.libmpf.ComplexResult: square root of a negative number` from `centre_cert.py:35`.

**Mechanism (read from the code).** `cabs_hi(x) = IV(HI(iv.sqrt(x.n2())))`, `tree_cert.C.n2 = re*re + im*im`. mpmath
multiplies `re * re` as two unrelated intervals, so if `re` contains 0 the product's lower endpoint is negative. When
an exact value is 0 (the even-power structure produces such values; I did not trace which tree entries), both
`re` and `im` straddle 0, `n2` gets a negative lower endpoint and `iv.sqrt` raises. No certificate condition has failed.
`n2` is also used in D₁₁ = g₁₁ − |g₁₀|²/d₀₀ and in the Gram entries; there a negative lower endpoint only widens a
valid enclosure and nothing raises, so `n2` itself is left alone.

**Fix (`extract/n2048_p3.py`, a loader; `centre_cert.py` is not edited).** h = HI(n2), asserted ≥ 0, result
IV(HI(iv.sqrt(IV(h)))). **Proved:** `cabs_hi` is only used as an upper bound of |x|; h ≥ re² + im² and sqrt is
increasing, so the result is an upper bound of |x| on every input; and whenever the original returns, both return
the upward-rounded √(upper endpoint), the same number. So the fix cannot turn a refusal into an acceptance where the
original returned, and it accepts nothing the certificate's own inequalities do not establish.

**Checked (finite; `p3_setup.py equiv`, setup run with both versions, every reported number compared):**

| Key | q | Original `cabs_hi` | P3 `cabs_hi` | Identical records |
|---|---|---|---|---|
| even-power input | 16,760,833 | arithmetic exception | certified, C3 2^−27.581 | — |
| even-power input | 8,380,417 | arithmetic exception | certified, C3 2^−27.095 | — |
| seed 101 direct / after two draws | 16,760,833 | certified | certified, −25.632199 / −24.970280 | yes / yes |
| seed 2026121409 / 2026121491 | 16,760,833 | certified | certified, −24.972821 / −23.894486 | yes / yes |
| fresh 2026121501 | 16,760,833 | certified | certified, −25.323563 | yes |
| seed 2026121304 after two draws; fresh 2026121551 | 8,380,417 | certified | certified, −26.417903; −25.933784 | yes; yes |
| §2's constructed input | both | certified | certified | yes |

My even-power inputs are my own construction (seed in the script); Astra's inputs were not available, so Astra's
C3 values (−30.996, −30.927) are for different keys and are not reproduced.

**Classification, and a defect in P2's and the reference generator's law.** `ComplexResult` is a subclass of
`ValueError`. `p2_setup.try_setup` and `extract_e1.keygen_certified` catch `ValueError` as "refusal, redraw", so
they would have silently counted this arithmetic exception as a certificate refusal. No such event is in any
archived P1/P2 record (all refusal lists are empty). `n2048_p3.classify` separates four outcomes:

- **certified** — setup returned;
- **refused: C0–C3 verdict** — `ValueError("key not certified: …")`, verdicts recorded;
- **refused: positivity** — one of two named asserts (`tree_cert.py:97`, `centre_cert.py:49`): an interval lower
  bound the certificate needs > 0 was not > 0;
- **arithmetic exception** — anything else; not a refusal, reported on its own.

The N = 1024 reference generator (`extract_e1.py`, row A) has the same `ValueError` behaviour and is deliberately
not changed here; whether to change it is a decision for the reference revision, not for this pilot.

## 4. Sampler composition with 4,096 calls, and where N and η enter

**Certificate regenerated.** `cert_c1.py 128 128 16` was rerun (393 s): no enclosure failure, per-call
ln R₅₁₃ ≤ 4.757092411243042·10⁻¹², and the output file equals the archived one in every field except the running
time. I re-ran the program; I did not re-prove the floating-point lemmas of §3.7 it relies on (premise).

**Composition (`p3_budget.py`, 200-bit intervals, upper endpoints; equal to `pilot_budget.json` to the digits shown):**

| Quantity | Value |
|---|---|
| Calls per extraction / extractions / scalar calls | 4,096 / 131,068 / 536,854,528 |
| Per-call target 2^−8 / calls | 7.276180·10⁻¹² (bound is 65.379% of it) |
| Exact vs forward, per extraction (§3.11(d)) | ≤ 2.910395·10⁻¹¹ |
| ln R₅₁₃ per extraction | ≤ 1.951416·10⁻⁸ |
| Pool total ln R₅₁₃ (either modulus) | ≤ 0.002557681197071 |
| Share of 2^−8 | ≤ 65.476639% |
| Eleven-level underflow sum | 106.8407 < 107; 107p < 2^−1004 < ETA = 2^−1000 |

**Review of the premises at N = 2048 with η = 1.298280334344292 (my reading; no other reader).**

- **§3.7 (per call).** The box is SIGMIN ≤ σ′ ≤ 1.7773, |μ′ − μ| ≤ 2^−23, |σ′/σ − 1| ≤ 2^−24, and the comparison is
  with D_{Z,μ,σ} itself. N does not occur. η enters only as SIGMIN, the lower edge of the box and the constant the
  sampler is called with; the certificate was generated for exactly this value. No smoothing condition is used.
- **§3.10(a) (translation lemma, exact output).** Induction on node size using linearity of split/merge and that
  they map integer polynomials to integer halves. Holds for any power of two. v·B = (qc, 0) uses only f G − g F = q.
- **§3.11.** (a) energy identity and (b) Π dᵢ = q^{2N} use det B = q^N (index of the q-ary lattice), any N. (d) uses
  τᵢ ≥ SIGMIN/(1 + 2^−24) and the bound 2x/(1 − x³) on |θ − 1|, per call and independent of N; N enters only as the
  number of factors 2N = 4,096, which doubles the per-extraction term to 2.91·10⁻¹¹ (in the table). Falcon's formula
  gives a larger η at N = 2048 (about 1.3117) because Falcon's own argument spreads a fixed ε over more calls; here
  the per-call term is evaluated explicitly at the smaller η and summed, so keeping η costs exactly the table's
  figures and nothing else in these three sections. I agree with Astra that no further smoothing requirement
  appears. IBE_BURN.md still says "N = 1024" and "2,048 … calls" (§3.3, §3.9, §3.11), "at most ten levels, < 75 p"
  (§3.10(b)), and the certificate JSON's own pool fields are N = 1024 counts; none is edited (row A), no P3 figure
  uses them, and this section is the N = 2048 reading.
- **Eleven-level allowance (§3.10(b), C3).** One more merge level: Σ_{j<11}(√2(1 + 2^−49))^j = 106.84 < 107, as
  already used by `centre_cert.py` when N = 2048. c(n), ρ(n) are computed by the program for n up to N.
- **What makes every call lie in the box** is per key: C2 (widths) and C3 (centres). Width margins are thin at
  N = 2048 (P1 report) and C3 has had as little as 0.118 bit of room (§2's constructed key) and 0.894 bit on a generator
  key (seed 2026121491).

**Replay of one extraction per modulus (`p3_replay.py`, 300 bits; finite, one identity each).** The binary64 inputs
of all 4,096 calls were recorded and compared with the exact recursion replayed on the same integers:

| | q = 16,760,833 (fresh 2026121502) | q = 8,380,417 (fresh 2026121552) |
|---|---|---|
| σ′ range (box 1.298280 … 1.7773) | 1.303390 … 1.770249 | 1.302764 … 1.771100 |
| max \|μ′ − μ\| (box 2^−23) | 2^−37.64 | 2^−37.83 |
| max \|σ′/σ − 1\| (box 2^−24) | 2^−44.51 | 2^−43.77 |
| Translation: (v − u)/q integral | yes | yes |
| Energy identity, relative error | 2^−287.9 | 2^−290.4 |
| Pivot identity Σ ln dᵢ − 2N ln q | 2^−280.2 | 2^−279.5 |
| Unit-triangularity (six calls) | holds | holds |
| Path ln(P_exact/P_forward) | 2.2·10⁻¹⁴ | 8.6·10⁻¹⁵ |

Astra reports that its own replays passed the same identities (no figures given to compare). The 65.48% budget therefore stands **conditional** on: the §3.7 lemmas,
the proofs of §3.10(a) and §3.11 (AI-read only), and C0–C3 holding for the key in use.

## 5. Admitted law for P3, and the planned 299-candidate trial

P3 generator = P2 generator (unchanged solver) with setup evaluated through `n2048_p3`: X ← proposal; redraw on
norm, f or g not invertible mod q, P2 solver `ValueError`; then setup; redraw only on **refused: C0–C3 verdict** or
**refused: positivity**; an arithmetic exception aborts and is reported. On every input where P2's setup returned or
refused by verdict, P3 does the same (§3), so P2's 24 fresh keys are also P3 outputs for their streams (by the proof in §3; the equivalence runs cover 2 of the 24).

Trial (to run on this pin; seeds fixed here in advance): q = 16,760,833, seeds 2026121601 … 2026121899 (299 seeds),
`p3_setup.py first seed`: each seed's generator runs to its **first** candidate reaching setup, setup runs once, and
that outcome is recorded whatever it is. No regression key is pooled. With 0 refusals in 299 the one-sided 95% bound
on the first-setup refusal rate would be 1 − 0.05^{1/299} = 0.997%; any refusals will be reported by class with a
Clopper–Pearson bound.

### 5a. Result of the trial (added after the tag; run on the pinned code at `c714900`)

Run before the focused reader reported; if a reader finding affects setup, the trial will be repeated on new seeds
and both reported. Finite measurement; `extract/p3_trial/` (299 records), `extract/p3_trial_summary.py`.

| | q = 16,760,833, seeds 2026121601 … 2026121899 |
|---|---|
| Candidates reaching setup (one per seed) | 299 |
| First setup outcome: certified | 299 |
| Refused: C0–C3 verdict / refused: positivity / arithmetic exception | 0 / 0 / 0 |
| One-sided 95% Clopper–Pearson limit on the first-setup non-certification rate | 0.997% |
| Proposals | 12,296 |
| Refused before setup: norm / gcd (solver `ValueError`) / f not invertible / g not invertible | 11,882 / 113 / 1 / 1 |
| C3 centre bound (log2), worst five | −24.005, −24.206, −24.281, −24.530, −24.555 |
| C3 centre bound (log2), best | −26.577 |
| Keys with less than 1 bit of C3 room | 0 |
| Worst binary64 width relative error (log2) | −42.19 |
| Exact preimage checks, 4 identities per key | 1,196 / 1,196 |

What this does and does not say. The limit 0.997% is for the event "the first candidate of a fresh stream that
reaches setup is not certified", under this program, platform and modulus; it is not a bound on anything else, and
says nothing about q = 8,380,417. No regression key is included (seed 2026121491 with 0.894 bit of room and the
constructed keys of §2–§3 are regression cases). The 113 "gcd" refusals are solver refusals; by §2 some of them may
be solvable inputs, which this trial does not separate. The two invertibility refusals are the first observed in
any N = 2048 run.

## 6. Not done / limits

- No human review; the P3 pin has had no reader at the time of writing.
- Astra's refined Gaussian figures are not reproduced (§1). Astra's own files were not available.
- The mass of "solvable but refused by the solver" under the proposal law is not estimated (§2).
- §3.7's floating-point lemmas are not re-proved; the certificate program was rerun (§4).
- The script defects of `p2_setup.py` recorded in P2's reader section are left as they are.
- Hardness, CCA, constant time and side channels are untouched by P3.

## 7. Focused-reader check of the pinned version (2026-12-14)

An AI reader (not a human; separate session, Part 1 derived and frozen before it opened any P3 file) checked tag
`ibe-n2048-pilot-p3`: `REVIEW_N2048_P3_fresh_reader.md`, frozen notes `REVIEW_N2048_P3_fresh_reader_part1_notes.md`.
It did not see §5a (the trial was not yet archived). I checked each finding against the code before changing anything.

**Verdict.** No error in a number, table entry or proof step. Its own interval code reproduces the six worst-case
entries of §1 to 10⁻⁹; reruns of `fail_2048_iv.py`, `p3_budget.py`, `cert_c1.py`, `p3_solvable.py`, `p3_even.py`
match the archive; replays on two keys of its own stay in the box; its independent reading of where N and η enter
agrees with §4 (two AI readings, not a proof review).

**Errors in my text or code, corrected after the tag.**
- **Classification (E1; confirmed by reading the four lines).** Besides the two asserts, a non-positive leaf or pivot
  enclosure can raise at `tree_cert.py:117`, `:128` and `centre_cert.py:74`, `:114`. `classify` filed that as
  "arithmetic exception, not a refusal". It is a positivity refusal. `n2048_p3.classify` now files exceptions at
  those four sites as **refused: positivity**. Conservative either way (nothing accepted). No input triggering it is
  known, so the new branch is untested. The trial of §5a is unaffected: all 299 outcomes are "certified", which this
  change does not touch.
- **Source of R (E2)** and **stale-text citations (E3)**: reworded in §1 and §4 above.

**Gaps, now stated.**
- **Solvable but refused.** The reader estimated it (its run, not mine, not rerun by me): 4,000 proposals at
  q = 16,760,833 without the norm filter gave 2,954 with gcd 1, 957 with even gcd (all unsolvable) and 89 with odd
  gcd > 1, all 89 solvable; about 2.2% of proposals. So the solver predicate removes a measurable part of the
  solvable mass, mostly at p = 12289. Also, P2's "8 gcd in 959" is 8 of the 32 proposals that passed the norm test.
- **mpmath version.** The "same number" argument of §3 relies on `iv.sqrt` returning the upward-rounded root of the
  upper endpoint. My runs used mpmath 1.4.1; the reader's 1.3.0 gave identical records.
- **Counting rule of the trial.** An arithmetic exception counts as "not certified" in the numerator
  (`p3_trial_summary.py`); none occurred.
- **Cause of the exact zeros (reader's derivation).** For f, g, F, G in Z[x²] the Gram entries are functions of x², so
  the odd part under the split vanishes and the child's off-diagonal entry is exactly 0. Whether other inputs can
  produce an exact zero is not proved either way.
- **`p3_solvable.py`** labels any solver `ValueError` as the degree-1 gcd refusal without inspecting it; the reader
  confirmed the gcd is 5^1024 for the archived input.
- **Astra's figures** cannot be checked from the archive.

**Not checked by the reader:** §3.7's floating-point lemmas and `cert_c1.py` itself; §3.11 line by line; the
comparison lemma of §4c(b); the reference recursion used by the replay; equivalence on the archived P2 keys (the key
files are not in the repository); the 299-seed trial; hardness, CCA, constant time. One observation it did not
pursue: unmodified falcon.py did not return in 14 CPU minutes on an even-power pair at N = 1024.
