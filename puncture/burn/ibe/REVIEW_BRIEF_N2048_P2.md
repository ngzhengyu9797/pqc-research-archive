# Brief for a fresh reader: N = 2048 exact-reduction pilot, revision `ibe-n2048-pilot-p2`

Repository: https://github.com/ngzhengyu9797/pqc-research-archive, tag `ibe-n2048-pilot-p2`. Use the tag throughout;
do not use `main`. Directory: `puncture/burn/ibe`. This is a research design study of an identity-based burn pool
(IB-BP). Nothing in it has had human cryptographic review, and this is not one either. The experiment is
exploratory: no N = 2048 parameter is adopted.

Code under review: `extract/n2048.py` (unchanged P1 module), `extract/n2048_p2.py`, `extract/p2_solver.py`,
`extract/p2_setup.py`, `fail/fail_2048.py`, `fail/fail_2048_k.py`, `extract/pilot_budget.py`, and what they load.
They need falcon.py (https://github.com/tprest/falcon.py) with `FALCON_PY` pointing at the checkout, numpy, mpmath.
Background: `IBE_BURN.md` 4b, 4c(b) (N = 1024 reliability and the Gaussian comparison lemma), 3.11.

## Order of work
Do Part 1 before opening `PILOT2_N2048.md`, `PILOT_N2048.md` section 9, `IBE_BURN.md` section 4g, any
`extract/p2_*.json`, `extract/p2_logs/`, `fail/fail_2048_k.json` or any `REVIEW_*.md`. Write Part 1 down with a
timestamp first and disclose any deviation. You may read the code at any time.

## Part 1: your own derivations and runs (no expected values are given)
Parameters: N = 2048; q = 16,760,833 and 8,380,417; secrets r, e1, e2 centred binomial with variance 1 (values in
[-2, 2]); extracted slot key s with per-coordinate width sigma = 1.298280334344292 * 1.17 * sqrt(q); du lossless.
Configurations: (1) q = 16,760,833, dv 3, rep 1; (2) same q, dv 4, rep 1; (3) q = 8,380,417, dv 3, rep 2 (bit
repeated at coefficient offsets 0 and N/2). One ciphertext uses ONE (r, e1) and four slots with independent keys.
1. Derive an upper bound on P(all four slots decode wrongly) for an honest ciphertext under the forward (ideal
   Gaussian-like, subgaussian) key law, treating correctly the fact that the four slots share (r, e1). Say whether
   the fourth power of the one-slot bound is valid. Evaluate your bound for the three configurations using the
   thresholds computed by `fail_2048.checks`. If you can, give a second bound from a Gaussian-tail comparison
   (IBE_BURN.md 4c(b)) and state precisely what shift |a|_1/2 you use for rep 1 and for rep 2.
2. NTRU solver: for f invertible mod q and f G - g F = q in Z[x]/(x^N + 1), say whether the result of one exact
   Babai step (round half up of (F f* + G g*)/(f f* + g g*)) at the top degree depends on which solution (F, G) it
   is given, and prove or refute. Check `adjdet`, `projection`, `reduce_exact` and the re-check in `n2048_p2.py`.
   Say whether replacing `_nmul` by Karatsuba changes any result.
3. Read `n2048_p2.py`, `n2048.keygen_bounded` and `p2_setup.py` and write down the probability law of admitted keys.
   What does it still depend on besides (f, g)? Which exceptions redraw, which abort?
4. Run `p2_solver.py` on: seed 101 with and without `--f1` (q = 16,760,833); seed 2026121409; seed 2026121491; and
   seed 2026121304 `--f1` at q = 8,380,417. Report proposal index, exactness of the NTRU equation, residuals, and
   P1-versus-P2 CPU time with `--p1`. Run `p2_setup.py regress` on at least seed 2026121491 and `p2_setup.py fresh`
   on at least two seeds of your own choosing; report C0-C3, refusal reasons and the decryption test.
5. Read the decryption test in `p2_setup.py`: does it really share (r, e1) and u across four distinct slots, use a
   separate extracted key per slot, and implement the rep-2 decoder and both compressions correctly?

## Part 2: audit
Read `PILOT2_N2048.md`, `PILOT_N2048.md` section 9 and `git diff 91aabc9 ibe-n2048-pilot-p2 -- puncture/burn/ibe`.
For every table and sentence: does it follow from the archived JSON and logs, and from your Part 1? In particular:
the configuration-3 Gaussian-tail discussion (which shift is valid, and whether the V-dependent Cauchy-Schwarz bound
is right); the uniqueness argument; whether P1's files other than the withdrawn column are untouched; whether fresh
and regression keys are kept apart; whether timing claims are worded within what four paired runs support; whether
anything is called proved, certified or secure that is only a finite run.

Out of scope: hardness of Decision-NTRU and ring-LWE (symbolic), the outer theorem, the 3.7 per-call certificate,
any parameter choice.

## Deliverable
A Markdown report attached to your final message. Verdict per item: holds, holds after a stated correction, or does
not follow, with the first wrong or unsupported step. Separate errors, gaps and presentation defects. Say what you
derived, what you only read, and what you did not check. Do not open a PR, do not push, do not move any tag.
