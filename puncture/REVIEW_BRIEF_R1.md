# Brief for an outside reviewer: four-slot puncturable KEM, revision `four-slot-review-r1`

Brief written by Ng (2026-12-10); archived here with two handoff notes. Use commit
`9b273da6431fd4023b8dfcaa4ffea1fed8c841cc` throughout (tag `four-slot-review-r1`). This file was added after the
tag and is not part of the frozen revision.

Base for links: https://github.com/ngzhengyu9797/pqc-research-archive/blob/9b273da6431fd4023b8dfcaa4ffea1fed8c841cc/

## Request
Please independently assess whether the classical chosen-ciphertext bound in section 3a of
`puncture/FOUR_SLOT_PROOF.md` follows for the four-slot puncturable KEM for offline first messages. The claim
concerns the independent-seed prototype in a three-random-oracle model. The adversary may request decapsulation
before puncturing the challenge and may obtain the surviving secret state afterward.
Experiment and construction: `puncture/FOUR_SLOT_PROOF.md` lines 17-61. Prototype: `puncture/proto/fourslot.c`.

1. Start with the factor-four decoding bound. Check whether every adaptive decoding failure, outside the charged
   coins-prefix collision, is covered by a fixed-message witness on a pre-sampled noise tuple. Verify that the
   selected key and its noise have the single-key marginal required by Stehle's fixed-message theorem. This step
   accounts for the largest statistical contribution, approximately 2^-97.86 at q_G = 2^64.
   Lemma F4: `FOUR_SLOT_PROOF.md` line 253. Stehle, ePrint 2026/3104, Theorem 2:
   https://opencryptology.org/2026/3104/text#page-17
2. Audit the oracle simulation and game hops. Check seed exposure after corruption, raw SHAKE stream consistency
   under planting, repeated decapsulation queries, and the transfer of the matrix-averaged bound in section 3c to
   seeded encryption. Trace G2 list uniqueness and the G3 stopping rule through the final inequality.
   Four-recipient reduction: line 68. G2 and G3: lines 153-179. Re-encryption hop: line 283.
3. Check the interpretation of the result. Verify the two module-LWE instances, the four-key hybrid, and the
   resources at which each distinguishing advantage is evaluated. The computational term remains symbolic.
   Assess the estimator comparison separately as evidence about the specified cost models.
   Simulator costs and estimates: lines 336-405.

Requested deliverable: a verdict on section 3a as written. For each issue affecting the theorem, identify the
first unsupported inference, give the corrected bound if available, and say whether the change affects the
numerical example. Possible outcomes: retain the claim, narrow it, or revise the construction.

## Handoff notes (known before review; not corrected in the frozen text)
1. Section 3e over-claims in one sentence. It says that by these tools the two instances are "no easier than the
   corresponding ML-KEM-768 instances". Read it as the narrower statement: for each available budget (768, 1,024
   and 1,792 scalar samples) the cheapest TESTED dual-hybrid choice is 672 samples at 2^195.0 modelled
   operations, and a larger instance can use that same choice by discarding samples.
2. Reproduction of the sensitivity check. `puncture/estimates/dual_hybrid_sensitivity.sage` as tagged runs ten
   sample counts (512 to 1,792). The output file `dual_hybrid_sensitivity_67e4e7d.txt` also records a second
   pass over six counts (656, 672, 688, 720, 736, 752), produced by the same script with only the list of counts
   changed. The minimum (672) is in the second pass. Environment: malb/lattice-estimator at 67e4e7d, SageMath
   10.10 (docker image sagemath/sagemath), pq-crystals/security-estimates at 75c2694.

## Who has checked what so far
- Devin (author of most of the text) and Ng are the only readers. Ng checked sections 2a (H3, H4, matrix seed,
  compression), 3 (G2, G3), 3c and the estimator inputs and outputs; Devin checked Ng's Lemma F4 and G3 reduction.
- Stehle 2026/3104 is a preprint; its statement and model were read, its proof and Lean formalisation were not
  checked by either of us.
- Not claimed: security against quantum adversaries, constant-time behaviour of the prototype, tree-derived seeds.
- Earlier partial review (before sections 2a, 3b, 3c existed): `puncture/REVIEW_FOUR_SLOT.md`.
- Benchmark that accompanies the claim: `puncture/FOUR_SLOT_BENCH.md` (sender 0.74 to 0.92 times a standard
  ML-KEM-768 encapsulation and 3.0 to 3.7 times the equally cached single-key cost; the two ratios belong together).

## Result of the fresh AI second reading (2026-12-10)
`REVIEW_SECTION_3A_R1.md`: a fresh session with only this brief, the tagged commit and the two cited papers.
Recorded result: fresh AI second reading found no gap in the derivation of the section 3a inequality. It asked
for the statement to be narrowed (name the two LWE distinguishers and their resources; state the dependence on
Stehle's Theorem 2 next to the formula) and listed four presentation defects. Devin checked each point against
the proof; all are applied in tag `four-slot-review-r2`, with no change to any figure. Human review is still open.
A human reviewer should use `four-slot-review-r2`.
