# Brief for a fresh reader: N = 2048 bounded generator and C0–C3 pilot, revision `ibe-n2048-pilot-p1`

Repository: https://github.com/ngzhengyu9797/pqc-research-archive, tag `ibe-n2048-pilot-p1`. Use the tag
throughout; do not use `main`, and do not open any file added after the tag. Directory: `puncture/burn/ibe`.
This is a research design study of an identity-based burn pool (IB-BP). Nothing in it has had human cryptographic
review, and this is not one either. The experiment under review is exploratory: no N = 2048 parameter is adopted.

Code under review: `extract/n2048.py`, `extract/pilot_solver.py`, `extract/pilot_deg8.py`,
`extract/pilot_setup.py`, `extract/pilot_budget.py`, `hardness/support_count_2048.py`, and the files they load
(`extract/extract_bench.py`, `extract_e1.py`, `tree_cert.py`, `centre_cert.py`, `samplerz_c.py`). They need the
falcon.py reference implementation (https://github.com/tprest/falcon.py) with `FALCON_PY` pointing at the checkout,
plus numpy and mpmath. Background: `IBE_BURN.md` sections 3.7, 3.10, 3.11 (N = 1024 sampler certificates and
transfer), `FEASIBILITY_N2048.md`.

## Order of work
Do Part 1 before opening `PILOT_N2048.md`, `IBE_BURN.md` section 4f, `FEASIBILITY_N2048.md` section 5, any
`extract/pilot_*.json`, `extract/pilot_logs/`, or any `REVIEW_*.md` file. Write your Part 1 results down with a
timestamp before going on, and disclose any deviation. You may read the code listed above at any time.

## Part 1: your own derivations and runs (no expected values are given)
Parameters: N = 2048; q = 16,760,833 (primary) and q = 8,380,417; secret proposal law of falcon.py's keygen
(rounded Gaussians, norm test 1.17² q); extraction width constant η = 1.298280334344292, sampler box
[η, 1.7773].
1. Exact reduction in Z[x]/(x^4 + 1): for f, g, F, G with A = F f* + G g* and D = f f* + g g*, derive the exact
   Babai rounding k and state what must be verified for it to be correct (form of D, inverse, sign, rounding).
   Then check `projection` and `reduce_exact` in `n2048.py` against your derivation, including the general-degree
   `adjdet`.
2. Run the NTRU solver of falcon.py unmodified at N = 2048, q = 8,380,417 on the candidate reached by
   `numpy.random.default_rng(2026121304)` after two draws `rng.integers(-100, 101, 2048)` (first proposal passing
   the norm test), with a pass cap on the reduction loop, and report what the loop does at each degree. Then
   apply your exact step where it fails and report whether f G − g F = q is reached, with the projection residual.
3. Read `reduce` and `keygen_bounded` and write down, in your own words, the probability law of the keys the
   generator admits (including the later setup refusals in `pilot_setup.py`). Say whether the limit rule is
   justified, what it rejects, and whether any refusal depends on anything other than (f, g).
4. With 4,096 sampler calls per extraction and 131,068 extractions, per-call Rényi bound
   ln R_513 ≤ 4.757092411243042e−12 (premise, from section 3.7), recompute the pool budget of section 3.11
   against the 2^−8 allowance, including the exact-recursion-versus-forward-law term, and say which steps of
   3.7, 3.10(a) and 3.11 depend on N. Recompute the underflow sum of 3.10(b) for eleven merge levels.
5. Run `pilot_setup.py fresh` on at least two seeds of your own choosing at q = 16,760,833 (about 4 minutes each)
   and report C0–C3, every refusal reason, extraction time and identity-key size.
6. Offline capacity: with S = 131,072 slots and four uniformly hashed slots per honest message, derive the
   fraction of spent slots after m messages and the probability that the next message finds all four spent.
7. Derive an upper bound on |supp(h)| / |R_q^×| at N = 2048 from the norm bound, for both primes.

## Part 2: audit
Read `PILOT_N2048.md` end to end, then `git diff 04bdfc7 ibe-n2048-pilot-p1 -- puncture/burn/ibe`. For every
table and sentence: does it follow from the archived JSON and logs, and does it agree with your Part 1? In
particular: is the stalled candidate really the one of F1; is anything described as certified, proved or general
that is only a finite run; are regression and fresh keys kept apart; are any refusals unreported; is the
admitted-law statement complete; are the corrections to `FEASIBILITY_N2048.md` (capacity, estimator gap) right;
does anything in the diff weaken or contradict the N = 1024 document. Check that the modules loaded by source
substitution in `n2048.py` contain no remaining N = 1024 constant that affects a result at N = 2048.

Out of scope: hardness of Decision-NTRU and ring-LWE (symbolic), the outer theorem of section 3.2, any parameter
choice.

## Deliverable
A Markdown report attached to your final message. Verdict per item: holds, holds after a stated correction, or
does not follow, with the first wrong or unsupported step. Separate errors, gaps, and presentation defects. Say
what you derived yourself, what you only read, and what you did not check. Do not open a PR, do not push, do not
move any tag.
