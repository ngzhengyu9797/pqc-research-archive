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
- Disappears entirely: the masked CBD1 sampler for r' (864 coefficients) and its NTT (linear).
- Shrinks, does not disappear: the masked H call. A masked hash of the secret message is still needed for K.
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
| Failure probability, honest sender | 2^-340 (spec); 2^-341.8 by my script | same |
| Failure probability, sender chooses r without the key | n/a (r is a hash output) | about 2^-167.5 (my estimate, r = all ones) |
| Failure, r chosen with knowledge of the key | n/a | failing r exist for a noticeable share of keys (rough calculation) |
Script: ntruplus/fail.py. It reproduces the specification's three failure figures to within 2 bits (-380.3/-341.8/
-260.9 against -379/-340/-260), then sets every coefficient of r to +1. "All ones" is my heuristic for the worst
key-independent r, not a proved maximum. ML-KEM-768 for comparison: 2^-164.86 (Stehle 2026/3104).

## Which part of the security argument needs a new proof
- NTRU+ gets worst-case correctness from ACWC2 (Theorem 3.2): both r and M are hash outputs, so the sender
  controls neither. Freeing r removes that for r. The CCA theorems (4.3, 4.4) take worst-case correctness as input.
- The variant would need a bound on an adversary finding a failing (r, m) without the secret key. That is the
  "failing-plaintext, non-generic" kind of statement recorded under open question 2, which is a proof problem.
- Rigidity and injectivity carry over (my reading; unproved for the variant). IND-CPA from OW-CPA via G is unchanged.

## Closest published constructions
- NTRU-HRSS / NTRU-HPS: sender samples r and M freely, receiver checks ranges, K = H(r, M), no regenerated
  randomness, correctness made perfect by parameter choice. The variant is this design with G and SOTP kept.
- The specification's CPA-NTRU+ decryption already contains the proposed check.
- ACWC (Duman et al.), which NTRU+ refines, exists precisely to avoid free sender-chosen noise at a small modulus.

## The dependency, and decision
Regenerating r from m is what makes r a hash output; that is the worst-case-correctness mechanism, not only a
validity check. Checking "r was derived from m" needs a hash and a sampler on the secret m. Dropping it makes r
sender-chosen, which lands between NTRU+ and NTRU-HRSS: it keeps NTRU+'s masked G and SOTP decode, which
NTRU-HRSS does not need, and gives up the correctness argument G and H were there to provide. For protected cost it
is no better placed than masked NTRU-HPS, whose ceiling is already recorded (a free ternary check leaves 2,534k
against 1,758k at order 2). I found no encoding change that removes a step without this trade.
Not shown: that no other encoding works. This is one examined change plus the dependency, not an impossibility proof.
CLOSED. Nothing built.
