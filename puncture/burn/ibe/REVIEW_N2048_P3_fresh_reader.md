# Fresh-reader review of the N = 2048 pilot P3 (`ibe-n2048-pilot-p3`, `c714900`)

**Who wrote this.** I am an AI reader (Devin), not a human cryptographer. This is not a human review, not a
security review and not an endorsement of any parameter. It checks statements in `PILOT3_N2048.md` and
`IBE_BURN.md` §4h against my own derivations, my own code and reruns of the archive's scripts.

**Procedure.** Brief `REVIEW_BRIEF_N2048_P3.md` (`180f4ba`). Part 1 (own derivations and code) was written and
frozen (`PART1_NOTES_frozen.md`, SHA-256 in `PART1_FREEZE.sha256`) before I opened `PILOT3_N2048.md`, `IBE_BURN.md`
§4h or any `p3_*` / `n2048_p3` / `fail_2048_iv` file. Part 2 was done on a separate clone checked out at the tag,
falcon.py at `5145a81`. The repository, its tags and PR state were not touched (the original checkout is clean; tags
p1/p2/p3 are at `21dc98d`/`6e76d45`/`c714900`).

**Environment of my reruns.** Python 3.10.12, mpmath 1.3.0 (gmpy backend, gmpy2 2.3.2), numpy 2.2.6, 8 cores, one
machine. The archive's traces show a different mpmath (`libmpf.py:1794`; mine raises at `libmpf.py:1375`).

Paths are relative to `puncture/burn/ibe/`. Line numbers are at the tag.

Evidence labels: **[own]** my derivation or my code; **[rerun]** the archive's script run by me; **[read]** code or
text inspection only.

---

## 1. Errors

I found **no error in a number, a table entry or a proof step** of `PILOT3_N2048.md` or `IBE_BURN.md` §4h. Three
statements are wrong or inaccurate as worded; none changes a figure.

**E1. The four-class taxonomy mislabels one genuine "cannot certify" outcome.** `PILOT3_N2048.md:128-134` and
`extract/n2048_p3.py:31-44` say an "arithmetic exception" is "anything else; not a refusal", and list exactly two
positivity preconditions (`tree_cert.py:97`, `centre_cert.py:49`). There are further places where a leaf or pivot
enclosure whose lower endpoint is not > 0 raises without an `assert`: `tree_cert.py:117` (`/ LO(x)` over leaves),
`tree_cert.py:128` (`iv.sqrt(b)` on a leaf enclosure: `ComplexResult` if `LO(b) < 0`, `ZeroDivisionError` if it
contains 0), `centre_cert.py:74` and `:114` (`iv.sqrt(lam / min LO(leaf))`). On such an input the certificate has
failed to establish positivity of a leaf, which is the same kind of event as the two named asserts, but `classify`
files it as "arithmetic exception" and the §5 generator aborts. Direction: conservative (nothing is accepted, nothing
is silently redrawn), so this is a labelling error, not a soundness one. It matters for §5: the planned trial would
report such an outcome as "not a refusal". I did not construct an input that triggers it. [read]

**E2. `PILOT3_N2048.md:41` "R per extraction from §4".** `fail/fail_2048_iv.py:23,37` takes ln R from
`extract/pilot_budget.json` (the P1 binary64 value 1.9514154462340223e-08), not from §4's interval upper endpoint
(`p3_budget.json`: 1.9514154462340227e-08). The script's docstring (`fail_2048_iv.py:16`) says so correctly
("binary64 value ... taken as a premise"). The difference is 4e-24 in ln R, about 2e-23 bit after transfer, far inside
the 1e-9 added at `fail_2048_iv.py:52`, so every reported endpoint remains a valid upper endpoint with the §4 value.
The table is not affected; the sentence and the word "independent of the binary64" files (`:37`) are slightly
inaccurate. [read + own arithmetic]

**E3. `PILOT3_N2048.md:170` "The text of §3.11 still says 'N = 1024' and '2,048 calls'".** §3.11 says "N = 1024" at
`IBE_BURN.md:1296` and uses the factor 2048 in its per-extraction sum; the phrase "2,048 calls" is at
`IBE_BURN.md:1011` (§3.8/§3.9 region), not in §3.11. Also stale and not listed in the report: §3.10(b)'s "at most
ten levels, < 75 p" text in `IBE_BURN.md`, and the pool fields of the regenerated `cert_c1_128_128_16.json`
(`calls_in_pool` 268,427,264, `fraction_of_budget_used` 0.3269), which are N = 1024 counts. `p3_budget.py:12` reads
only the per-call bound, so no P3 figure uses the stale fields. Citation-level only. [read]

## 2. Gaps (statements that are true as far as I checked but under-supported or incomplete)

**G1. "How much proposal mass lies in 'solvable but refused' is not estimated" (`PILOT3_N2048.md:86-89`, `:212`).**
It can be estimated. My frozen Part 1 (Q3): 4,000 Gaussian proposals at N = 2048, q = 16,760,833, no norm filter;
gcd = 1: 2,954; gcd even: 957, all unsolvable; gcd odd > 1: 89, **all 89 solvable** (exact gcd(f, g, x^N + 1) over
F_p for every prime p of the gcd). So about 2.2% of proposals (rough 95% interval 1.8-2.7%), about 2.9% of solvable
ones, are solvable and refused, mostly through p = 12289. A heuristic count over primes p ≡ 1 mod 4096 gives 2.3%.
The 8 "gcd" in 959 of `:87-88` is 8 of the 32 proposals that passed the norm test (I recounted the 24 `p2_fresh_*`
files: 927 norm, 24 ok, 8 gcd); that is consistent with about 1/4 "both norms even" plus this effect and cannot
separate them. My experiment has no norm filter and is one run. [own]

**G2. The mpmath version is not pinned.** The "same number wherever the original returns" argument
(`PILOT3_N2048.md:105-108`, `n2048_p3.py:12-15`) rests on mpmath's `iv.sqrt` returning the upward-rounded root of the
upper endpoint. That held in my mpmath 1.3.0 (20,000 random intervals in Part 1; identical records in every equiv
rerun) and evidently in the author's different version, but the report's "Reproduce" block (`:13-22`) pins only
falcon.py. [own + rerun]

**G3. Equivalence was run on 2 of P2's 24 fresh keys.** `PILOT3_N2048.md:200` ("P2's 24 fresh keys are also P3
outputs for their streams") follows from the proof at `:105-108`, not from runs: the archived `p3_equiv_*` files
cover fresh 2026121501 and 2026121551 only (`:116-120`). The inference is sound if the proof is; it should be
labelled "proved", not left reading like "finite". [read]

**G4. Trial design (§5, `PILOT3_N2048.md:195-206`).** The arithmetic is right (1 − 0.05^(1/299) = 0.99691%) and
"first candidate per seed, no pooling, seeds fixed in advance" does give 299 draws from the candidate law (proposal
conditioned on norm, invertibility and solver return), assuming independent numpy streams. Not specified:
(a) how an "arithmetic exception" enters the count (numerator, denominator or abort of the trial); with E1 this is
not a formality; (b) only q = 16,760,833 is planned, so the bound says nothing about configuration 3's modulus;
(c) the bound is for this platform and this mpmath (verdicts are evaluated numerically); (d) the Clopper-Pearson
level and sidedness for the non-zero case. The trial itself has not been run at the pin (`:22`), so there is no
result to check.

**G5. The cause of the exact zeros is not traced** (`PILOT3_N2048.md:99`, stated by the author). My Part 1 gives
it: for f, g, F, G in Z[x²], |f|² + |g|² is a function of z², the odd part under `split_` vanishes, so the child's
G10 is exactly 0 and both coordinates of its enclosure straddle 0. The same holds for Z[x^(2^j)]. Neither the report
nor I proved that no other input class produces an exact zero in L10, so "no archived run contains one"
(`IBE_BURN.md:1846`) is a statement about the archive only. [own]

**G6. `p3_solvable.py:54-55` labels any `ValueError` from `ntru_solve` as "at degree 1: gcd != 1"** without
inspecting where it was raised. For the constructed input I confirmed the gcd of the absolute norms is exactly
5^1024 by my own computation, so the label is right here. [own]

**G7. Replay is non-interval evidence.** `p3_replay.py:58,66` compares at 300-bit `mp` (not interval) arithmetic
against the archive's own reference recursion `ref_compare.Ref`. Margins are 14 bits (centres) and 20 bits (widths),
so rounding in the comparison is immaterial, but the reference is the archive's code; I did not write a second one.
The report labels this "finite, one identity each" (`:178`), which is accurate.

**G8. Astra statements are unverifiable from the archive.** `PILOT3_N2048.md:56-62, 122-123, 169, 192`: Astra's
files are not in the repository. What I can confirm is only that −156.39, −218.90, −152.40 are numerically weaker
than (hence implied by) the bounds I computed, and that the "conservative variable-shift figures" quoted at `:59-60`
equal the script's truncated endpoints. "These agree with the figures Astra reports" (`:192`) is unchecked.

## 3. Confirmed

**§1 reliability (`PILOT3_N2048.md:24-65`, `IBE_BURN.md:1837-1841`).**
- ‖w ± Jw‖₁ ≤ 4N for two blocks, hence T′ = T − 2N: my Part 1 proof is the same pair argument; exhaustive for small
  N and random at N = 2048 in `part1/q1_check.py`. The bound is attained. ‖w ± Jw‖₁ ≤ 2V and ‖w ± Jw‖₂² = 2V also
  hold (J is orthogonal and skew). The P2 statement "not justified" was indeed wrong, and `PILOT2_N2048.md:133-135`,
  `PILOT_N2048.md:283-285` now say so. [own]
- Law of V: (3 + 4z + z⁴)^4096 / 8^4096 equals my (6 + 8x + 2x⁴)^4096 / 16^4096. [own]
- `fail_2048_iv.py` rerun (about 90 s): output JSON **identical** to the archived `fail/fail_2048_iv.json`. [rerun]
- My independent interval code (`part1/q2_bounds.py`, written before reading the script) gives, worst-case shift,
  after transfer: config 1 −39.8422245993 / −156.460516346; config 2 −56.0459976222 / −218.985303184; config 3
  −38.8441362013 / −152.468166583 (k = 1 / k = 4). The script's endpoints agree to 1e-9. [own]
- All 18 table entries (`:45-50`) and the 4h figures (`IBE_BURN.md:1840-1841`) are the JSON endpoints truncated
  toward zero, as stated at `:52`. [rerun]
- v = 0 (`fail_2048_iv.py:48`): bounded by 1. The true failure probability at V = 0 is 0, so this is conservative;
  P(V = 0) = (3/8)^4096 is irrelevant numerically. min(1, g) is implemented as an upper bound (`:50`); the choice of
  the smallest-upper-endpoint shift (`:43`) is valid; the V-dependent shifts min(v, √(2Nv), 4N) and
  min(2v, √(4Nv), 4N) are correct. [read + own]
- "Chernoff per V" lies below P2's single-λ figures (`:53-54`). [rerun]
- Astra's −152.40 is a valid worst-case bound given T′ = T − 2N (−152.408 linearised in `fail_2048_k.json`). [read]

**§2 solver vs solvability (`PILOT3_N2048.md:67-89`, `IBE_BURN.md:1841-1843`).**
- For f invertible mod q, fG − gF = q is solvable iff (f, g) = R; gcd(N(f), N(g)) = 1 is sufficient and not
  necessary; for p = 2 the norm test is exact. Derived in Part 1 with the same counterexample mechanism (different
  primes above one rational prime) before reading the report. [own]
- `p3_solvable.py 1` rerun at **both** moduli: output identical to the archived logs apart from timings. [rerun]
- On the two keys my reruns produced, with my own code: fG − gF = q by my own exact product; f ∈ (5, x^1024 − 2),
  g ∈ (5, x^1024 + 2), g ∉ P₁, f ∉ P₂; gcd(f, g, x^N + 1) over F₅ has degree 0; gcd of the absolute norms is exactly
  5^1024; the order of 5 mod 4096 is 1024, so the two ideals are prime and are the only primes above 5. The reduced
  residual: max |projection coefficient| 0.49976 (q = 16,760,833) and 0.49946 (q = 8,380,417) by my binary64 FFT
  (the archive's exact check is `p3_solvable.py:60`). Setup: C0-C3 pass, C3 2^−24.453 and 2^−23.118, as in the table
  (`:81-82`). [own + rerun]
- "Strictly smaller event than solvability" (`:85`): confirmed, and quantified in G1.

**§3 setup exception (`PILOT3_N2048.md:91-137`, `IBE_BURN.md:1843-1848`).**
- Mechanism: found independently in Part 1 (`re*re` as unrelated intervals, negative lower endpoint, `iv.sqrt`
  raises `ComplexResult`, a `ValueError` subclass), reproduced there on an N = 1024 even-power key. [own]
- `p3_even.py 1` rerun at both moduli: same output as archived except the mpmath line numbers in the trace; the
  unmodified setup raises from `centre_cert.py:35`. F, G have only even powers; fG − gF = q by my own product. [rerun
  + own]
- Repair `n2048_p3.py:26-28` is the repair I wrote in Part 1: upper bound of |x| on every input; identical value
  where the original returns; `cdiff_hi` (`centre_cert.py:38-40`) uses `** 2`, which mpmath squares correctly
  ([-1,2]² = [0,4]), so it needs no change; other `n2()` uses take no square root. The new `assert h >= 0` cannot
  fail for a valid enclosure. So no input on which the original returned or refused by verdict changes outcome. [own]
- `p3_setup.py equiv` reruns: even_1 at both moduli (original: arithmetic exception; P3: certified, C3 2^−27.581 and
  2^−27.095, as at `:114-115`), solvable_1 at q = 16,760,833 (identical records), and a key I generated myself
  (seed 777001: identical records, C3 2^−25.721). The archived equiv JSONs match rows `:116-120`. [rerun]
- `extract_e1.py:77` and `p2_setup.py:27` do catch `ValueError`, so they would have counted the exception as a
  refusal (`:125-127`). I scanned all 92 non-P3 JSON files in `extract/`: no record with `returned: false` and no
  non-empty refusal list (the one hit, `extract_e1_seed101.json` `sheared_key_refused`, is a deliberate test). [read]
- Line references `tree_cert.py:97`, `centre_cert.py:49`, `centre_cert.py:35` are correct. [read]

**§4 composition (`PILOT3_N2048.md:139-193`, `IBE_BURN.md:1848-1851`).**
- `cert_c1.py 128 128 16` rerun (178 s): certified, no enclosure failure, order 513, per-call
  4.757092411243042e-12; the output file differs from the archived one **only** in `seconds`. [rerun]
- `p3_budget.py` rerun: `p3_budget.json` byte-identical to the archived file. Table `:147-155` matches it;
  131,068 × 4,096 = 536,854,528; 65.379% and 65.476639% recomputed. My Part 1 figures (2.9104e-11, 1.95142e-8,
  2.5577e-3, eleven levels 106.84 p) agree. [rerun + own]
- N and η reading (`:157-176`): agrees with my Part 1 audit. §3.7 is per call and N-free with η only as SIGMIN;
  §3.10(a) is N-free; §3.11(d) uses an explicit theta bound at τ ≥ SIGMIN/(1 + 2^−24), not a smoothing statement, so
  retaining η doubles the N-dependent terms and requires nothing else; eleven levels give < 107 p. I also found no
  further smoothing requirement. This is two AI readings, not a proof review. [own]
- `p3_replay.py` on **my own** keys (seed 777001 at q = 16,760,833, seed 777002 at q = 8,380,417; both first
  candidates, certified, 4 extractions with exact preimage relation): 4,096 calls each; every call in the box;
  σ′ ∈ [1.299427, 1.775648] and [1.302214, 1.771847]; max |μ′ − μ| 2^−37.36, 2^−37.42; max |σ′/σ − 1| 2^−44.15,
  2^−44.35; energy identity 2^−289.2, 2^−292.8; pivot identity 2^−279.4, 2^−280.0; triangularity holds; path
  ln(P_exact/P_forward) 3.0e-14 and −3.3e-14. The translation (`p3_replay.py:54-57`: m = (v − u)/q asserted
  integral, reference run on z + m, centre compared as μ′ + m) is the §3.10(a) lemma applied correctly; the box test
  (`:66`) is the certificate box asserted in `p3_budget.py:11`. The archived replay tables (`:181-190`) match the
  archived JSONs. Note the width margin on my q = 16,760,833 key: min σ′ − SIGMIN = 0.00115, thinner than on the
  archived key (0.0051), consistent with "width margins are thin" (`:174`). [rerun]

**§5 law (`PILOT3_N2048.md:195-200`).** The description matches the code: `n2048.keygen_bounded` loops on norm,
invertibility and solver `ValueError` (`n2048.py:118-119`), `p3_setup.py:33-35` runs setup once on the first
candidate through `classify`. Scope statements (`:3-5`, `:64-65`, `:208-215`): no parameter adopted, Decision-NTRU
and five-sample ring-LWE symbolic, finite runs only. I found no place where P3 claims more than that.

## 4. Not checked

- The floating-point lemmas of `IBE_BURN.md` §3.7 and the correctness of `cert_c1.py` itself (I only reran it).
- The proofs of §3.8, §3.9, §3.10(b) beyond the level count, and the N = 2048 root-table constants c(n), ρ(n), eps_w
  (`PILOT3_N2048.md:173`).
- §3.11's proof line by line; I audited where N and η enter, not every inequality.
- The Gaussian comparison lemma of §4c(b) itself (used as a premise in both my bounds and the archive's).
- `ref_compare.Ref`, `exact_ratio.theta`, `n2048.projection` and the P2 exact reduction: used, not re-derived
  (projection cross-checked in binary64 only).
- `p3_solvable.py`'s Z[i] Euclid code line by line; I checked its output instead.
- Equivalence reruns on the archived P2 keys (key_101, key_−101, 2026121409, 2026121491, −2026121304, fresh keys):
  the key pickles are not in the repository. I compared the archived JSONs with the report only.
- solvable_1 equiv at q = 8,380,417 (archived JSON read, not rerun).
- The 299-candidate trial: not run by the author at this pin and not run by me.
- Astra's figures, derivations and inputs (G8); the refinement −156.906, −219.496, −152.910.
- Whether inputs outside Z[x^(2^j)] can trigger the `cabs_hi` exception, and any input triggering E1.
- Hardness, Decision-NTRU for the admitted law, ring-LWE, CCA, constant time, side channels.
- Platform dependence: one machine, one Python, one mpmath.
- An observation from Part 1 I did not pursue: the **unmodified** falcon.py `ntru_solve` did not return in 14 CPU
  minutes on an even-power pair at N = 1024 (killed). P2's exact reduction returns on such inputs at N = 2048.

## 5. Files of this review (outside the repository)

`PART1_NOTES_frozen.md`, `PART1_FREEZE.sha256`, `part1/*.py` (Part 1 code), `part2_checks.py` (own checks on rerun
keys), `run_part2.sh` and `logs/` (reruns). Only the report and the frozen notes are attached.
