# Brief for an independent reader: IB-BP N = 2048 pilot P4

Repository `ngzhengyu9797/pqc-research-archive`, tag `ibe-n2048-pilot-p4` (commit `11d04cd`), directory
`puncture/burn/ibe`. falcon.py: github.com/tprest/falcon.py at `5145a81` (set `FALCON_PY` to its checkout).
You are an AI reader, not a human cryptographer; say so in your report. Report errors, gaps and unsupported
statements; do not soften. Do not fix anything in the repository and do not move tags. Nothing here is an adopted
parameter set; both hardness assumptions (Decision-NTRU for the admitted key law, five-sample ring-LWE) are symbolic
and out of scope. No erasure, CCA, constant-time or deployment claim is intended; flag any sentence that reads as one.

## Part 1 — before opening PILOT4_N2048.md, IBE_BURN.md §4i, or any `p4_*`, `setup_v1`, `c2_*`, `rice_2048` file

Write your own answers, with your own code, and freeze them in a notes file (attach it):

1. f, g ∈ Z[x]/(x^2048 + 1), q odd. (a) Show when f G − g F = q is impossible because of the prime 2. (b) The solver
   `n2048_p2` (falcon.py's field-norm recursion with exact reduction) refuses unless gcd(N(f), N(g)) = 1. Given a
   refused pair that is solvable, propose a transformation that lets the same solver produce a solution, and prove it.
   (c) With `extract/p3_setup.py first <seed>` logs in `extract/p3_trial/` (q = 16,760,833), classify every "gcd"
   refusal of at least 20 seeds yourself.
2. Rice code of `extract_bench.rice_encode(s, 12)` for s ∈ Z^2048 with independent coordinates D_{Z,σ},
   σ = 1.298280334344292 · 1.17 · √16760833. Give a rigorous upper bound on P(code longer than P bytes) for
   P = 3856, 3872, 3904, 3968, then on the probability that any of 131,072 keys overflows after a Rényi transfer
   P_real ≤ (P_fwd · R)^(512/513) with ln R ≤ 1.9514154462340227e-8 per key.
3. Read `extract/tree_cert.py`, `extract/centre_cert.py` and `extract/n2048_p3.py` (`classify`). List every statement
   that can raise when an interval enclosure is not strictly positive. Can `classify` file an unrelated `ValueError`
   as a positivity refusal? Construct a case.
4. A receiver stores 4 fixed-size key records per ciphertext on a file and must (i) never release a session key
   before the four records are durably overwritten, (ii) tolerate a crash at any point, (iii) tolerate two processes
   decapsulating at once, (iv) detect a restored old file. Write down the write/sync order you would require, what
   each of (i)–(iv) needs from the platform, and what cannot be achieved by a file-level program at all.

## Part 2 — then read PILOT4_N2048.md and IBE_BURN.md §4i and check every statement

- §1: rerun `p4_refusals.py` on several seeds and `p4_refusals_summary.py`; rerun `p4_regress.py`. Check that the
  classification is complete, that the exact checks are exact, that P3's solver predicate is really unchanged
  (`git diff b1aff79 ibe-n2048-pilot-p4 --stat`), and the "12 of 311" statement.
- §2: is every `PATCHES` substitution in `setup_v1.py` sound (a check that only refuses)? Is the claim "v1 certifies
  only if the pinned programs return the same verdicts" proved? Are all raise sites covered, with the right
  predicate (lower endpoint > 0, NaN)? Does `classify` decide by type only? Rerun `p4_setup_test.py fixture`,
  one `equiv` and one `sites` run per dimension. Are the injected faults faithful to the sites they claim to exercise?
- §3: check `fail/rice_2048.py` is a rigorous upper bound (bucket probabilities, tail of the MGF, normaliser, grid over
  λ, transfer, union) and compare with your Part 1 numbers. Is the bit-length formula exactly that of the encoder?
- §4–§5: read `c2_scheme.py` and `c2_store.py` as a specification. Encodings unambiguous? Domain separation
  injective? Slot selection unbiased and distinct? Does decapsulation match IBE_BURN.md §2 (list every difference)?
  Can any path release K, or leak which slot matched, before the burn is synced? Check the state machine against
  your Part 1 answer: torn header writes, crash during recovery, lock scope, `open()` racing a burn, the anchor
  ordering, records that fail their checksum, overflow. Rerun `c2_test.py 64 first_2026121601` (key from
  `p3_setup.py first 2026121601`) and at least one other master key / pool size; add adversarial cases of your own.
  Does each row of the §5 table follow from `c2_test_S64.json`?
- §6: is every statement about durability correctly limited? Is anything claimed that a VM-level test cannot show?
- Anything claimed anywhere in the report that is not supported by an archived output or a proof.

Deliver: a report file (errors / gaps / confirmed / not checked, each with file and line), your frozen Part 1
notes, and a clear statement of what you did not check.
