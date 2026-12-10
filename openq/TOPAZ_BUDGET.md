# Topaz: could a cheaper decoder buy one higher masking order at the same total cost?

Status: CLOSED AT PAPER STAGE. The budget cannot be determined from published evidence. Nothing built.

## Decision in one sentence
We need a masked implementation of Topaz decryption (public proof verification + 3d public-by-shared ring products
+ 256 one-bit compressions at q = 11017217), timed at orders 2 and 3 on one platform, to determine the budget.
No such implementation or timing is published, and no existing implementation can supply it as it stands.

## The three numbers asked for
| Quantity (Topaz, one platform, one parameter set) | Value | Source |
|---|---|---|
| Total decryption, order 2, incl. proof verification | not published | Topaz (ePrint 2026/459, version of 2026-09-22) has no implementation and no timings |
| Total decryption, order 3, incl. proof verification | not published | same |
| Message decoding, order 3 | not published | same; only an operation count (256 shared 1-bit compressions, Table 2) |
| Fresh masking randomness | not costed | the paper gives no randomness counts for decryption |
The authors state that an implementation and experimental evaluation are still required (end of section 6.5).
Searches for a Topaz/Rutile implementation found none. (Two web searches; not an exhaustive check.)

## What is published
- Structure (section 6.5, Table 2): after public NIZK verification, decryption needs 3d public-by-shared ring
  products and one 1-bit compression of 256 coefficients. No masked hash, sampling, re-encryption or comparison.
- Sizes (Table 1): Topaz pk 4.64 KB, ct 33.40 KB, 128-bit estimated; ML-KEM-768 pk 1.184 KB, ct 1.088 KB,
  Category 3. About 82% of the ciphertext is the proof. Parameters n = 256, k = 3, 24-bit q.
- Sender: two Rutile encryptions plus an LNP22 proof. No timing published. Lattice proofs of this family are
  generally reported at millisecond scale on desktop CPUs, i.e. far above ML-KEM-768's ~34k-cycle encapsulation
  (my expectation; not measured, and no figure exists for Topaz's relation).

## Proxy calculation (NOT a Topaz figure)
Bos et al. masked Kyber768, Cortex-M4 (STM32F407G), Table 2, thousand cycles, randomness generation included:
| | Order 1 | Order 2 | Order 3 |
|---|---:|---:|---:|
| indcpa_dec (masked CPA decryption) | 174 | 2,916 | 9,288 |
|   of which compress (256 one-bit compressions) | 61 | 2,767 | 9,102 |
|   of which unpack + poly_arith | 112 | 149 | 185 |
If Topaz decryption were "public verification V + this CPA decryption", V is independent of the order and cancels:
    budget = (V + 2,916) - (V + 9,288 - 9,102) = 2,730k cycles
against 9,102k for the existing decoder, i.e. a replacement would have to be about 3.3x cheaper at order 3.
So on this proxy the budget is POSITIVE, unlike Sable (where a free decoder still left order 3 above order 2).
Why it is only a proxy: (a) Kyber's q = 3329 against Topaz's 24-bit q, which changes both the compression gadget
and the arithmetic; (b) Topaz has no ciphertext compression; (c) Bos's conversion is known to be slow, and faster
gadgets (Coron et al.) would shrink both the decoder cost and the budget; (d) different scheme, so no ratio here
transfers.

## Why this does not serve the original KEM goal
- Receiver-side: the proxy says decoding dominates the secret-dependent part, so a decoder gain could matter there.
- Whole scheme: the gain leaves the 33.4 KB ciphertext, the proof generation at the sender, and the 128-bit
  target in place. "Encapsulation close to ML-KEM-768" fails before the decoder is reached.
- Missing measurement, and who can supply it: a masked Rutile decryption could be assembled from published
  gadgets (Raccoon-style arithmetic, a 1-bit compression gadget adapted to q = 11017217) plus an LNP22 verifier
  for Topaz's relation. That is a new implementation project, not a measurement on existing code.

Lap ends here.
