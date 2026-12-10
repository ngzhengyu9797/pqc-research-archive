# Construction lap: cut randomness regeneration and the consistency check (paper only)

Screen (Sable, Scabbard Table 6, order 3): secret generation 1,666k + comparison 1,488k = 3,154k; order 3 -> order 2
budget needs -2,132k, so whatever replaces those two steps may cost at most 1,022k. Screening target, not a law.

## 1. Construction (R = NTRU ring, q = 2^k, f = 3f'+1, h = 3g/f, f', g small, g a unit mod 2, h a unit mod q)
Sender:   sample ternary r, m.   c = h*r + m mod q.   K = H(m, c).   Sends c only. Nothing is derived by hashing m.
Receiver: a = f*c mod q                      (linear on shares of f; c public)
          m = (centred lift of a) mod 3      (masked non-linear decode, one per coefficient)
          r = (c - m) * h^-1 mod q           (linear on shares of m; h^-1 public)
          valid iff r_j^3 - r_j = 0 mod q for every coefficient j   (2 masked multiplications each, no conversion)
          K = H(m, c) if valid, else H(z, c).
Batching the test: kappa = 128 fresh public random 0/1 combinations of the values y_j = r_j^3 - r_j (linear on
shares), then 128 masked zero tests, only the final AND is opened.
What is gone: the masked PRF/XOF and masked sampler for re-encryption, the re-encryption itself, and the
coefficient-by-coefficient ciphertext comparison.

## 2. Security argument to investigate
Assumption: one-wayness of c = h*r + m for ternary r, m (NTRU). Target claim: IND-CCA in the (Q)ROM through the
transform for rigid deterministic schemes with implicit rejection (as used by NTRU-HRSS; cited from memory).
- Honest parties agree: if every coefficient of 3g*r + f*m is below q/2 for all ternary r, m (worst-case bound, as in
  NTRU-HRSS), decode returns m, then r is recovered exactly and passes.
- Invalid ciphertexts: mod 2^k, x^3 - x has five roots: 0, +-1, 2^(k-1)+-1 (checked numerically for k = 4, 11, 13).
  Lemma A (UNPROVED: my sketch, unreviewed): an accepted c equals h*(r0 + 2^(k-1)*d) + m with r0 ternary, d a 0/1
  pattern, m = decode(c). Then f*c = (3g*r0 + f*m) + 2^(k-1)*(g*d mod 2). Where g*d is odd the lifted value moves by
  q/2, which is not 0 mod 3, so decode would not have returned m: contradiction. Hence g*d = 0 mod 2, and d = 0 when
  g is a unit mod 2. So accepted = honest. Needs: the worst-case bound above, and care with the exact NTRU ring
  (HRSS works modulo Phi_1*Phi_n; not checked).
- Lemma B (UNPROVED: my sketch): no polynomial over Z_2^k vanishes at 1 and -1 without vanishing at 1 + 2^(k-1). So the
  polynomial alone can never be exact mod 2^k; exactness must come from the decoder as in Lemma A. For prime q
  the cubic is exact by itself (and for odd prime powers; see closing corrections).
- CONJECTURES: (i) public fresh combination coefficients are safe when only the final bit is opened (Coron et al.
  require masked coefficients for their variant; not resolved here); (ii) soundness 2^-128 of 0/1 combinations mod
  2^k (each misses a non-zero vector with probability at most 1/2); (iii) probing security of the composition.

## 3. Price and precedent
Closest published: NTRU-HRSS (rigid, recovers r, range check, no re-encryption) with the high-order masking of
Coron-Gerard-Trannoy-Zeitoun, ePrint 2022/1188 (CGTZ). NTTRU (2019/040) for the fast-key-generation ring.
| | Sable | NTRU-HRSS + CGTZ (published) | This page |
|---|---|---|---|
| Regenerate randomness | masked XOF + sampler | none (recovered linearly) | same as NTRU |
| Consistency check | masked comparison of whole ciphertext | conversion per coefficient of r, then range test | cubic identity + 128 combinations + 128 zero tests |
| Masked decode | 256 coefficients, 1 bit | n ~ 700 coefficients, mod 3 | same as NTRU |
| Ciphertext / public key | 1,024 / 992 B (Sable paper) | 1,138 / 1,138 B (hrss701) | same as NTRU |
| Sender | ~ML-KEM class | faster than ML-KEM encaps in published tables | same as NTRU |
| Key generation | ~ML-KEM class | several times ML-KEM (inversion); not re-measured | same as NTRU |
So the two steps Ng names are already removed by published NTRU. The only new element here is the form of the check.

Does the new check pay? Operation counts per decapsulation (n = 701), not cycles:
- published: 701 arithmetic-to-Boolean conversions + tests;
- this page: 1,402 masked multiplications + 128 conversions + 128 x 701 share-wise additions per share.
At CGTZ's order 3 (AVX2, ntruhps2048509, their Table 8) the ternary check is 676k of 3,210k (21%); the mod-3 decode
is 1,457k (45%) and is untouched. So the ceiling for the new check is 21% of that implementation, before its own
cost. I could not show it is cheaper at order 3; unmeasured.

[NOT USED IN THE DECISION: mixes platforms and schemes] Screen against Sable (CRUDE: per-coefficient rate from Sable, gadget ratios from CGTZ; different papers, moduli,
platforms): decode 701 x (280k/256) = 767k; check + mod-3-to-mod-q + packing at CGTZ's ratio to decode
(0.68) = 523k; total about 1,290k against the 1,022k + 280k = 1,302k allowed. Borderline: undecidable on paper.
This borderline figure is for PUBLISHED masked NTRU and does not depend on my check.

## Obstacle (reason to stop)
1. The step that survives in every variant is the masked decode: any scheme that recovers its randomness must
   decode all ~700 coefficients, against 256 one-bit decodes in Sable/Kyber. This is the same component as the
   parked Topaz lead.
2. Modulus conflict: cheap masked decode wants q = 2^k (Sable); NTT-speed key generation wants prime q (NTTRU:
   6.4k-cycle key generation on the authors' Skylake); the cubic check is exact alone for prime q and odd prime powers (corrected below), and at 2^k
   its batched zero test loses field soundness (1/2 per combination). I found no modulus satisfying all three.
Not materially different from published NTRU + CGTZ. Stop before benchmarking.
Not read in full: CGTZ beyond sections 6, 8; "Fast first-order masked NTTRU" (COSADE 2023); masked sntrup hardware
paper (TCHES 2024). One search for prior use of the cubic identity; none found, which is weak evidence.

## Closing corrections (Ng/Astra review) and decision
- Same-implementation ceiling (CGTZ Table 8, AVX2 ntruhps2048509): order-3 decapsulation 3,210k, ternary check 676k.
  A free check leaves 2,534k > 1,758k (order 2). So this check alone cannot buy one masking order on that baseline.
  Retained screen: a candidate aiming to buy a higher masking order on this NTRU baseline must save work outside
  the ternary check.
- The cubic is exact over odd prime powers too: for q = p^k, p odd, at most one of x-1, x, x+1 is divisible by p, so
  that factor must vanish mod p^k; roots are exactly 0, +-1 (checked numerically for 9, 27, 81, 25, 125, 49, 343,
  2187). This narrows the modulus conflict in the Obstacle section; it gives no speed or security result for a KEM.
  (My note: p = 3 would clash with NTRU's use of 3 as the small modulus.)
- The sketch changes more than the check. Published NTRU-HRSS uses Lift(m), inverts h modulo Phi_n, and derives the
  success key from the encoded pair (r, m); the sketch uses H(m, c). Neither the decoder argument (Lemma A) nor the
  chosen-ciphertext claim transfers without redoing them for these differences. The ~700 decoded coefficients are
  specific to the HRSS parameter set.
- UNPROVED: Lemma A (decoder excludes the extra roots), Lemma B, and every masking claim (public combination
  coefficients, 2^-128 soundness, probing security).
CLOSED as a new-KEM candidate; not implemented. Recovering the randomness returns to published NTRU; the cubic test
is a separate idea about implementing one check.
