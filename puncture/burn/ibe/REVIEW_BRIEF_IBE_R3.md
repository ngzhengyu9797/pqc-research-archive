# Brief for a fresh reader: honest decoding reliability of IB-BP, revision `ibe-burn-review-r3`

Repository: https://github.com/ngzhengyu9797/pqc-research-archive, tag `ibe-burn-review-r3` (commit e017a7e).
Use the tag throughout; do not use `main`. Document: `puncture/burn/ibe/IBE_BURN.md`. This is a research design
study, not a deployed scheme; nothing in it has had human cryptographic review.

## Order of work (important)
The document and the repository contain numerical results and the conclusions of earlier readers. Do the
derivation in Part 1 **before** you read any of: section 4b(e), section 4c, any `REVIEW_*.md` file, any `.json`
or `.log` under `puncture/burn/ibe/fail/`, or the result-bearing parts of the scripts there. Part 1 needs only
this brief, section 2 (the scheme), section 3.11(e) (the transfer statement, taken as a premise) and
`extract/extract_bench.py` lines defining `comp` and `decomp`. Write your Part 1 results down (with the time)
before opening Part 2 material, and say in the report that you did.

## Part 1: derive independently
Setting. R_q = Z_q[x]/(x^N + 1), N = 1024, q = 8380417. Public key h. Slot i has target c_i = Hid(i) (random
oracle, uniform in R_q) and user key (s1, s2) with s1 + s2 h = c_i mod q. Sender: m in {0,1}^256; r, e1 <- chi^N;
u = Compress(r h + e1, du); four distinct slots S = Hs(u, H(h)) (random oracle); for each slot j, e2_j <- chi^(256 rep),
v_j = Compress(trunc(r c_{S_j} + e2_j) + Encode(m), dv), trunc = first 256 rep coefficients, Encode(m) puts
m_b (q+1)/2 at coefficients b + 256 t, t < rep. Receiver, per slot: w = Decompress(v_j) - trunc(Decompress(u) s2) mod q,
then Decode.
- Compress(x, d) = floor((x 2^d + floor(q/2)) / q) mod 2^d. Decompress "nearest": floor((y q + 2^(d-1)) / 2^d).
  Decompress "low" (u only): ceil((2y - 1) q / 2^(d+1)) mod q.
- Decode, rep = 1: bit = floor(((w + floor(q/4)) mod q) / ((q+1)/2)). rep = 4: y_t = min(w_t, q - w_t) for the
  four coefficients carrying the bit; bit = 1 iff y_0 + y_1 + y_2 + y_3 >= q - 1.
- chi: "ternary" uniform on {-1, 0, 1}; "CBD eta" = sum of eta fair bits minus sum of eta fair bits (eta = 2:
  variance 1; eta = 4: variance 2).
- Forward law of a slot key: the 2,048 coefficients of (s1, s2) are independent centred discrete Gaussians
  D_{Z, sigma}, sigma = 1.298280334344292 * 1.17 * sqrt(q), independent of h and of the sender's coins, and
  c := s1 + s2 h. Premise from section 3.11(e), not to be re-proved here: for every admitted master key and any
  event E depending on k distinct slots' (c, s), P_real(E) <= (P_forward(E) R^k)^(512/513) with
  ln R <= 2048 * 4.757092411243042e-12 + 1.455198e-11.
- Rows (chi, rep, du, dv, Decompress(u)): A (CBD2, 1, 23, 4, nearest); B (ternary, 1, 22, 4, nearest);
  B-low (ternary, 1, 22, 4, low); D-nearest (CBD2, 1, 22, 4, nearest); D (CBD2, 1, 22, 4, low);
  E (CBD2, 1, 23, 3, nearest); F (ternary, 1, 22, 3, low); C (CBD4, 4, 21, 3, nearest).

Derive, with proofs you would stand behind, for an honest sender (fresh coins independent of keys and oracles):
1. The exact expression of the decoder input in terms of r, e1, e2, the compression errors and (s1, s2), and
   integer thresholds: what must hold of the noise for a wrong bit, for rep = 1 and for rep = 4.
2. An upper bound on P(at least one of the 256 bits is wrong at one given slot) under the forward law, for each
   row. Do not assume that r h is uniform or that compression errors are independent of e1 unless you prove it.
   State exactly which variables are independent of which.
3. The same for "all of k given distinct slots fail" (k = 4), given that the four slots share r, e1 and u.
4. The transfer to real (extracted) keys via the premise, including whether it survives averaging over the
   sender's coins and the choice of slots by Hs(u, H(h)), which depends on those coins.
5. What can be said about P(message lost) when earlier ciphertexts, possibly adversarial, have erased some
   slots. State precisely the event and what the probability is over.
6. Numerical values of your bounds for every row (log2), with your own code.
7. Whether changing the receiver's Decompress rule for u, or dv, affects any step of the security argument in
   sections 3.0 to 3.2 (read those for this item).

## Part 2: compare and audit
Now read sections 4b and 4c and the scripts `fail/fail_bound.py`, `fail/fail_mills.py`, `fail/fail_check.py`,
`fail/fail_regress.py`.
- For every claim there (thresholds, independence, moment bounds, the Gaussian comparison used for the sharper
  tail, the treatment of compressed u, the rep = 4 sign patterns, the k-slot bound, the transfer, the live-slot
  statements, the eps_u figures, the security-compatibility paragraph), say whether it follows, and give the
  first unsupported or wrong inequality where it does not. Compare every number with yours.
- Check that the code computes what the text says. Rerun the scripts in a **clean output directory**:
  `fail_mills.py` skips any row already present in `fail_mills.json`, so delete or move the archived JSON
  first, or your run reproduces nothing. Scripts that touch keys need the pinned https://github.com/tprest/falcon.py
  at commit 5145a81, FALCON_PY pointing at it and SIGMA_MODE=falcon; `fail_regress.py` uses saved keys from
  `extract/` (it regenerates them if absent, which takes minutes per key).
- Section 4b(b) contains the sentence that the minimum-summed-distance rule for rep = 4 "would use the
  threshold q + 1". Decide whether that is right for odd q and say what the correct statement is.
- Only after all of the above, read `REVIEW_IBE_R3_reliability_astra63.md` and
  `REVIEW_IBE_R4_reliability_astra63_699beb7.md` and note any point on which you disagree with them or with
  the corrections made in response.

## Deliverable
A Markdown report attached to your final message, plus your own scripts. For each of the items above: holds,
holds after a stated correction, or does not follow. Separate (i) errors, (ii) code/text mismatches, (iii)
assumptions you confirm are needed, (iv) presentation defects. Say what you derived yourself, what you only
read, what you ran, and what you did not check. Do not open a PR, do not push, do not move the tag.

## Known before review (no results)
- The bounds are claimed only for honest senders, conditional on section 3.11 and on chi being sampled exactly.
- Final sums in the scripts are float64, not interval arithmetic.
- No parameter row is adopted; row A is the reference. Decision-NTRU and ring-LWE are symbolic assumptions and
  are not part of this review. The centre-error certificate (C3) is not part of this review.
