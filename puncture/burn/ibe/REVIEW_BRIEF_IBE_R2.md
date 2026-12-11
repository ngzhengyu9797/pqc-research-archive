# Brief for a fresh reader: the constants of the centre-error bound C3, revision `ibe-burn-review-r2`

Use tag `ibe-burn-review-r2` of https://github.com/ngzhengyu9797/pqc-research-archive throughout. Document:
`puncture/burn/ibe/IBE_BURN.md`, sections 3.9(a) to (c), 3.9(e) and 3.10(b). Code: `puncture/burn/ibe/extract/
centre_cert.py` (functions `consts`, `exact_tree`, `bound`, `certify`, reduced-target branch only), with
`tree_cert.py` for the interval tree and `extract_e1.py` (`extract`, `_ffs`) for the operations being bounded.
Pinned third-party code: https://github.com/tprest/falcon.py at commit 5145a81, files `fft.py` (split_fft,
merge_fft, fft, mul_fft, add_fft, sub_fft), `ffsampling.py` (ffldl_fft, ffsampling_fft), `fft_constants.py`.
Scripts expect FALCON_PY pointing at that checkout and SIGMA_MODE=falcon.

## The one claim to check
For every key on which `extract_e1.setup` returns, every c in [0, q)^N and every integer history reachable
under SamplerZ C-1 (each returned z has |z - mu'| <= 19), every binary64 centre mu' that `extract_e1._ffs`
passes to SamplerZ satisfies |mu' - mu| <= 2^-23 and |mu'| < 2^52, where mu is the centre of the exact
recursion (exact roots, exact tree of the same integer basis, exact reduced target) on the same preceding
integers. The claim is that `centre_cert.certify(...)["reduced"]["C3"] == True` implies this, given the stated
rounding model.

A previous fresh reader (report `REVIEW_IBE_R1_fresh_reader.md`) confirmed the structure of the argument
(errors measured against the exact step applied to the erroneous input; each new error multiplied by a gain;
induction over call order) and did NOT re-derive the constants. That is the job here.

## What to derive independently, operation by operation
Work from the pinned source lines, not from the text of 3.9. For each item give your own bound and compare it
with the text and with the code; report every place where yours is larger.
1. Rounding model (3.9a). Which floating-point operations `split_fft`, `merge_fft`, `fft` (the recursive
   merge cascade applied to an integer vector), `sub_fft`, `mul_fft`, `add_fft` and the division `x / Q`
   actually perform, in CPython, on complex and real operands. Is sqrt(5) u the right constant for CPython's
   complex product as it is implemented? Are the multiplications by 0.5, i, -i exact as claimed, including the
   n = 2 level? Is the complex-by-integer division one rounding per component?
2. Root tables. eps_w(n) = max |w' - w| over the 15-digit constants: how `consts()` computes it, whether the
   pairing of each table entry with its exact root is right, and whether conj(w') has the same error.
3. Per-level constant c(n) = eps_w(n) + (1 + sqrt 5) u, c(2) = u, in the norm of 3.9(a): derive the split
   error and the merge error for an input pair in that norm, including the first-order cross terms and what
   the slack factor SLK = 1 + 2^-40 is asked to absorb. State whether c(n) is a valid bound for both halves
   of a split and for both outputs of a merge, relative to which norm (input or output, exact or computed).
4. Merge cascade rho(n) = (1 + rho(n/2))(1 + c(n)) - 1, rho(2) = 0. Is rho(2) = 0 right for the fft of an
   integer vector and for the merge of two sampled integers at the bottom? Is the recurrence valid when the
   two children carry independent errors (pair norm)? Is `fft(u) / Q` bounded correctly by
   E0 = E1 = (rho(N) + u (1 + rho(N))) ||u|| / Q with ||u|| <= sqrt(N) q / 2?
5. The node step (3.9c and `bound`): every term of Ep, E0b, om, inj0, inj1, Ea, Ea0, acc0, acc1, T0b, Z1, Ez,
   mr. In particular: (i) whether z1' - z1 is bounded by rho(n)(T1 + R1) when the integers are those of the
   computed run and R1 is the residual bound for the exact inputs; (ii) the rounding of sub_fft, mul_fft and
   add_fft in sequence and whether any first-order term is missing from om; (iii) whether "use whichever
   bound is smaller" (imin) is sound at each child; (iv) whether the quantities passed down to the children
   (T, E, acc) are bounds on what the children's formulas assume.
6. The two exact facts of 3.9(b): the residual bound R1 = rho_max sqrt(2 sum_{leaves under D11} d_l / min D11)
   and the gain sqrt(lambda_max / d_l), including the claim that the eigenvalues of a child Gram matrix at a
   slot are the two split entries of the pivot vector, and the use of intervals' upper/lower endpoints
   (max of HI, min of LO) in the right directions.
7. Circularity: RHO = 19 + 2^-20 is used inside the bound that is then required to be <= 2^-20. Check the
   induction over call order makes this legitimate for every call, including the first.
8. Underflow (3.10b): the allowance ETA = 2^-1000 added where errors are created, and the count behind
   "at most 75 * 2^-1073".
9. The acceptance line of `certify` (reduced branch): that the tested quantities are upper endpoints and
   that `st["mu"]` and `st["maxabs"]` bound |mu'| and every intermediate magnitude.

## Deliverable
A Markdown report attached to your final message. Verdict on the claim: holds, holds after a stated
correction, or does not follow. For each discrepancy: the first unsupported or wrong inequality, your corrected
constant, and the effect on the six archived bounds (2^-27.03 to 2^-28.15, `centre_cert_keys.json`) - rerun the
checker with your constants if they differ. Separate (i) errors, (ii) code/text mismatches, (iii) stated
assumptions you confirm are needed, (iv) presentation defects. Say what you derived yourself, what you only
read, what you ran, and what you did not check. Do not open a PR and do not push.

## Known before review
- Assumed, not proved: IEEE binary64 round-to-nearest, no fused contraction, CPython's complex product and
  division formulas, correctness of mpmath interval arithmetic.
- The pinned-target branch (3.9d) is inconclusive and not part of the claim.
- Observed errors are far smaller than the bound (about 2^-38); that is not evidence for the constants.
- Readers so far: Devin (author), Ng, and one fresh AI reader who checked structure only. No human reviewer.
