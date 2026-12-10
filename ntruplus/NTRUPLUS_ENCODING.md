# NTRU+864: can one encoding change remove a protected step from Algorithm 13?

Status: CLOSED AT PAPER STAGE. Source: NTRU+ specification of 2026-07-10 (sections 3, 4.2, 5.2, 6, Table 7; read in
those sections, not in full). No masked NTRU+ implementation or timings were found (one web search).

## Existing and proposed steps
| | NTRU+ (Algorithms 12-13) | Proposed "free-r" variant |
|---|---|---|
| Sender | m random; (K, rho) = H(m, F(pk)); r = CBD1(rho); M = Encode(m, G(r)); c = h r + M | r = CBD1(fresh randomness); m random; M = Encode(m, G(r)); c = h r + M; K = H(m, r, F(pk)) |
| Receiver 1 | M = (c f mod q) mod 3 | same |
| Receiver 2 | r = (c - M) h^-1 | same |
| Receiver 3 | m = Decode(M, G(r)), with range check | same |
| Receiver 4 | (K, rho') = H(m, F(pk)) | K = H(m, r, F(pk)) (shorter output) |
| Receiver 5 | r' = CBD1(rho'), NTT | REMOVED |
| Receiver 6 | accept iff Decode succeeded and r = r' | accept iff Decode succeeded and every coefficient of r is in {-1, 0, 1} |
The proposed validity rule is exactly step 4 of the specification's own CPA decryption (Dec', section 5.2.2), and
with the rigid SOTP it accepts exactly the honest ciphertexts c = h r + Encode(m, G(r)). So the scheme becomes a
rigid deterministic encryption of the pair (r, m), to which the NTRU-HRSS style key derivation applies.

## What protected work disappears, and what replaces it
- Disappears: the masked CBD1 sampler for r' (864 coefficients). The forward NTT on r' also goes, BUT Algorithm 13
  holds recovered r in NTT form and the ternary test is on ordinary coefficients, so a direct implementation adds an
  inverse NTT on r. The transform saving is therefore not established; it needs a costed alternative.
- Changes, does not disappear: the masked H call. It emits fewer bytes but now absorbs an encoding of r (about
  1,296 bytes in the spec's encoding), so its net cost is open and may be higher.
- Replaced, not removed: the masked equality test r = r' becomes a masked ternary range check on r. Because
  q = 3457 is prime, r^3 - r = 0 is an exact form of that check (archived cubic idea); unmeasured.
- Remains: the mod-3 decode, the masked G over the 1,296-byte encoding of r (about 10 SHAKE-256 blocks absorbed),
  and the SOTP range check.
- Only same-implementation evidence available (masked ntruhps2048509, Coron et al., order 3): the ternary check is
  21% of decapsulation and the mod-3 decode 45%. That is a different scheme; it shows the replacement check is not
  small, and it is not a figure for NTRU+.

## Price
| | NTRU+864 | Free-r variant |
|---|---|---|
| Sender work | 36k cycles AVX2 on the authors' machine (Table 7) | about the same (one H output shortened; my reading, unmeasured) |
| Ciphertext | 1,296 bytes | 1,296 bytes |
| Worst-case message, r random per the scheme's model, random key | 2^-340 (spec Table 7, published worst-case message correctness); 2^-341.8 by my script | same experiment, same figure |
| One fixed r (all ones), M and key random | not an experiment the KEM permits | about 2^-167.5 (my estimate for this single r) |
| r chosen using the secret key | not applicable | hand calculation only; it establishes no public ability to find a failure |
Script: ntruplus/fail.py. It reproduces the specification's three failure figures to within 2 bits (-380.3/-341.8/
-260.9 against -379/-340/-260), then sets every coefficient of r to +1. "All ones" is one fixed r chosen by
heuristic, not a proved maximum. Stehle's 2^-164.86 (ePrint 2026/3104) is a PROVED UPPER BOUND for an ML-KEM-768
message chosen independently of the key pair. These three exponents come from different experiments (what is chosen,
what is random, estimate versus proof) and cannot rank the two KEMs.

## Which part of the security argument needs a new proof
- CORRECTED (Ng/Astra, checked against Figure 5, Theorem 3.2 and Figure 14): two roles of randomness must be kept
  apart. (a) The encryption-level theorem, ACWC2 Theorem 3.2, already has r sampled with fresh coins; its worst case
  is over messages m and its probability averages over honestly sampled r. It still describes its own experiment
  for the variant. (b) The KEM transform (Figure 14) derives r from the message and checks r = r'' in
  decapsulation. The variant drops that check, so it loses the published KEM security argument (Theorems 4.3, 4.4),
  not the encryption theorem. My earlier sentence attributing the loss to Theorem 3.2 was wrong.
- The variant would need a bound on an adversary finding a failing (r, m) without the secret key. That is the
  "failing-plaintext, non-generic" kind of statement recorded under open question 2, which is a proof problem.
- Rigidity and injectivity carry over (my reading; unproved for the variant). IND-CPA from OW-CPA via G is unchanged.

## Closest published constructions
- NTRU-HRSS / NTRU-HPS: sender samples r and M freely, receiver checks ranges, K = H(r, M), no regenerated
  randomness, correctness made perfect by parameter choice. The variant is this design with G and SOTP kept.
- The specification's CPA-NTRU+ decryption already contains the proposed check.
- ACWC (Duman et al.), which NTRU+ refines, exists precisely to avoid free sender-chosen noise at a small modulus.

## The dependency, and decision
Regenerating r from m and checking it is the consistency check the published KEM proof depends on; it is what stops
a sender from choosing r. Checking "r was derived from m" needs a hash and a sampler on the secret m. Dropping it makes r
sender-chosen, which lands between NTRU+ and NTRU-HRSS: it keeps NTRU+'s masked G and SOTP decode, which
NTRU-HRSS does not need, and gives up the correctness argument G and H were there to provide. For protected cost it
is no better placed than masked NTRU-HPS, whose ceiling is already recorded (a free ternary check leaves 2,534k
against 1,758k at order 2). I found no encoding change that removes a step without this trade.
Not shown: that no other encoding works. This is one examined change plus the dependency, not an impossibility proof.
CLOSED. Nothing built.

## Closing record (Ng/Astra review)
Freeing r removes a sampler, introduces a different protected check (with an inverse NTT and a larger hash input
still to be costed), and leaves a new proof obligation for chosen-ciphertext security. Net saving unresolved.
A future proposal earns another lap when it explains both how the receiver does less protected work and why its new
acceptance rule preserves chosen-ciphertext security.
