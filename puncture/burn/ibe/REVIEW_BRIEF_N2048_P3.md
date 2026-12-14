# Brief for a focused independent reader: IB-BP N = 2048 pilot P3

Repository `ngzhengyu9797/pqc-research-archive`, tag `ibe-n2048-pilot-p3` (commit `c714900`), directory
`puncture/burn/ibe`. falcon.py: github.com/tprest/falcon.py at `5145a81` (set `FALCON_PY` to its checkout).
You are an AI reader, not a human cryptographer; say so in your report. Report errors, gaps and unsupported
statements; do not soften. Do not fix anything in the repository and do not move tags. Nothing here is an adopted
parameter set; both hardness assumptions (Decision-NTRU for the admitted key law, five-sample ring-LWE) are symbolic
and out of scope.

## Part 1 — before opening PILOT3_N2048.md, IBE_BURN.md §4h, or any `p3_*`/`n2048_p3`/`fail_2048_iv` file

Write your own answers, with your own code, and freeze them in a notes file (attach it):

1. Let w ∈ {−2,…,2}^{2N} (two blocks of N = 2048 coefficients), J the map acting on each block as multiplication by
   x^{N/2} in Z[x]/(x^N + 1). What is the maximum of ‖w + Jw‖₁ and ‖w − Jw‖₁? Prove it.
2. V = sum of squares of 4096 independent centred-binomial(2) variables (values −2..2 with weights 1,4,6,4,1 / 16).
   Give the exact law of V. With `fail/fail_2048.py` (thresholds T via `checks`) and the Gaussian comparison lemma
   of IBE_BURN.md §4c(b), compute rigorous (interval or exact-rational) upper bounds on
   Σ_v P(V = v)·min(1, g(v))^k for k = 1, 4 for the three configurations of PILOT2_N2048.md, using the worst-case
   ℓ₁ shift you proved in 1.
3. For f, g ∈ Z[x]/(x^2048 + 1) with f invertible mod q: when exactly does f G − g F = q have a solution? Is
   "gcd of the absolute norms N(f), N(g) equals 1" equivalent to that? Prove or give a counterexample class.
4. Read `extract/tree_cert.py` (class C) and `extract/centre_cert.py` (`cabs_hi` and its uses). Can `cabs_hi` raise
   on a key for which every C0–C3 inequality holds? If so, on which inputs, and what is the narrowest sound repair?
   Which Python exception type is raised, and how do `extract_e1.keygen_certified` and `p2_setup.try_setup` treat it?
5. Read IBE_BURN.md §3.7 (statement and box only), §3.10(a), §3.11 and the underflow paragraph of §3.10(b). List
   every place where N or the value η = 1.298280334344292 enters. Is anything in them invalid at N = 2048 with that η
   (Falcon's formula would give about 1.3117)?

## Part 2 — then read PILOT3_N2048.md and IBE_BURN.md §4h and check every statement

- §1: the proof, the table (rerun `fail/fail_2048_iv.py`; check the code is a rigorous upper bound: law of V,
  interval handling, the v = 0 term, the transfer step, truncation of printed figures), and the statements about
  P2's and Astra's figures.
- §2: the construction in `extract/p3_solvable.py` (is the input really solvable, really refused, and does the
  script's own solver return a correct reduced solution?). Rerun at one modulus at least.
- §3: the mechanism claim, the proof that the replacement returns the same number wherever the original returns and
  cannot accept anything new, and the classification in `n2048_p3.classify` (are the two "positivity" asserts the
  right ones; can a genuine refusal be misfiled as an arithmetic exception or the reverse?). Rerun `p3_even.py` and
  one or two `p3_setup.py equiv` cases.
- §4: rerun `p3_budget.py` (and `cert_c1.py 128 128 16` if time allows, about 7 minutes on 5 cores); check the
  N/η reading against your Part 1 answer; check `p3_replay.py` measures what the report says (in particular the
  translation by m and the box test) and rerun it on a key you generate yourself.
- §5: is the P3 admitted law stated completely and consistently with the code? Is the planned trial design sound
  (first candidate per seed, no pooling, the stated confidence bound)?
- Anything claimed anywhere in the report that is not supported by an archived output or a proof.

Deliver: a report file (errors / gaps / confirmed / not checked, each with file and line), your frozen Part 1
notes, and a clear statement of what you did not check.
