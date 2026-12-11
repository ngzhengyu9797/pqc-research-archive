# Brief for a fresh reader: IB-BP sampler bound, revision `ibe-burn-review-r1`

Use commit `414691143992e5adce40bff054cd44b3127a3731` throughout (tag `ibe-burn-review-r1`) of
https://github.com/ngzhengyu9797/pqc-research-archive . This file was added after the tag and is not part of the
frozen revision. Document: `puncture/burn/ibe/IBE_BURN.md`, sections 3.2 to 3.11. Code and archived outputs:
`puncture/burn/ibe/extract/`. Pinned third-party code: https://github.com/tprest/falcon.py at commit 5145a81
(the scripts expect it via the FALCON_PY environment variable, with SIGMA_MODE=falcon).

## The one claim to check end to end
For every key the specified generator admits, does the implemented joint law of the revealed pairs satisfy the
stated pool bound?

Unpacked:
- "specified generator": the proposal law of the prototype key generator conditioned on the per-key tests C0, C1,
  C2 (3.8d, `tree_cert.py`) and C3 for the reduced target (3.9e-f, 3.10b, `centre_cert.py`).
- "implemented": the reference extractor E-1/C-1 (`extract_e1.py`, 3.10c) with SamplerZ revision C-1
  (`samplerz_c.py`), run on the checked tree.
- "revealed pairs": (Hid(i), s2_i) for the N_slots - 4 = 131,068 identities, Hid uniform (game E0 of 3.2).
- "stated pool bound": ln R_513(implemented || forward law of game E1) <= 1.278841 * 10^-3 for the pool (3.11e),
  built from the per-call certificate of 3.7 (`cert_c1.py`, `cert_c1_128_128_16.json`), the input conditions
  supplied by C2 and C3 for every target and every reachable integer history, the exact output formula and
  translation lemma (3.10a), and the pointwise ratio of the exact recursion to the forward law (3.11a-d).

## Deliverable
A verdict on that claim as written: holds, holds after a stated narrowing, or does not follow. For each issue
that affects it, identify the first unsupported inference, give a corrected statement or bound if you can, and
say whether the numbers change. Separate (i) gaps in the mathematics, (ii) places where the code does not
implement what the text analyses, (iii) assumptions the text states and you merely confirm are needed,
(iv) presentation defects. Say what you verified by reading, what by running, and what you did not check.

## Known before review (stated in the text; no need to rediscover)
- Sections 3.4 to 3.6 are history: 3.5's K <= 1.001 envelope and L2 computation are wrong and superseded by 3.7;
  3.4's row f and 3.3's Klein-based estimate are superseded by 3.11. 3.9d (pinned target) is inconclusive and
  not part of the claim.
- Assumed, not proved: IEEE-correct binary64 round-to-nearest without fused contraction, CPython's complex
  product, C pow(y, 2.0) within one ulp, correctness of mpmath interval arithmetic and of the author's own
  interval code in `cert_c1.py`; the per-call certificate is a finite-grid enclosure, not machine-checked.
- Not claimed: constant time, a C implementation, post-quantum CCA security, security of the scheme. dNTRU for
  the conditioned key law and five-sample ring-LWE are symbolic. The rejection rate of C0-C3 on fresh keys is
  unknown (six saved keys, seeds 101-106, all pass). The 228 MiB benchmark of 5a is the original extractor's.
- Readers so far: Devin (author) and Ng, who proposed the identities of 3.11 and several corrections and
  reran parts of the computations. No one else.
