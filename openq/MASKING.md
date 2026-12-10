# Masked decapsulation: Kyber768 vs Scabbard (published figures only; nothing measured here)

## Figures (all Cortex-M4, k cycles; different boards/compilers/papers => cross-setup, not same-platform)
First-order masked Kyber768, Heinz et al. 2022/058 (STM32F407): decaps 2,978; re-encryption 2,168 of which masked
  noise sampling 1,243 (42% of total), masked matrix-vector 497; comparison 351; three masked hashes 332.
Scabbard masking study, arXiv 2311.08040, Tables 4-8 (authors' M4 setup), decaps at order 1 / 2 / 3:
  Sable (MLWR n=256 l=3, 2^169 PQ)   2,431 / 4,348 / 6,480    random bytes 12,496 / 39,152 / 75,232
  Florete (RLWR n=768, 2^157 PQ)     2,621 / 4,844 / 7,395
  Espada (MLWR n=64 l=12, 2^128 PQ)  4,335 / 6,838 / 9,861    random bytes 11,496 / 39,320 / 85,296
  Kyber768 [Bos et al.]              3,116 / 44,347 / 115,481 random bytes 12,072 / 902,126 / 2,434,170
  Kyber768 [Bronchain-Cassiers]     10,018 / 16,747 / 24,709
Closest Scabbard set to Kyber768's target: Sable (same n, l; authors' 2^169 PQ). Espada is 2^128 PQ and at first
order is SLOWER than both first-order Kyber768 implementations (4,335 vs 2,978 / 3,116); its advantage is at orders 2-3.

## Design choices that account for the difference (authors' explanation + table breakdown)
1. LWR instead of LWE: re-encryption samples 1 secret vector instead of 7 noise polynomials. Kyber's masked noise
   sampling alone is 1,243k; Sable's whole secret generation is 427k.
2. Power-of-two moduli: A2B/B2A conversions and compression are shifts, no prime-modulus conversion.
3. Smaller CBD (eta=1 in Sable/Florete): fewer masked bits per coefficient.
4. Fewer/lighter compared coefficients (Table 2).
Espada's unmasked cost is polynomial arithmetic (2,157 of 2,422k) which masks almost linearly (1.44x/2.12x/2.79x);
that is why it looks better masked than unmasked.

## What remains expensive in every FO-based design (Sable order 3: 6,480k)
masked XOF+CBD 1,666k; masked comparison 1,488k; masked G 379k; arithmetic 2,086k. First three grow ~quadratically.

## Construction changes already published
uSaber (uniform secrets: no CBD); Saber/Scabbard (above); hash-based / decompressed masked comparison; POLKA (no
re-encryption, leveled); Rutile/Topaz, ePrint 2026/459 (sum-of-uniforms noise + Naor-Yung with public NIZK check
replacing FO: decryption needs only 3d shared multiplications and one 1-bit compression, but ct = 33.4 KB vs 1.088).

## Change I considered and reject
Keep FO; derive the re-encryption secret as a sum of d+1 small terms, each expanded UNMASKED from its own opened seed
(masked G outputs the seeds), one term added per share with refreshes (Raccoon's AddRepNoise applied to
re-encryption). Removes the masked XOF+CBD (Sable order 3: about 1,666k -> one masked squeeze + cheap unmasked XOFs).
Status: REJECTED FOR LACK OF A CONVINCING SECURITY ARGUMENT. Its security is unclaimed both in the probing model and
on hardware. Concerns (my reasoning, unproven): seeds are deterministic functions of the decrypted message, so replay
plus averaging on unmasked values may defeat the masking; noise grows with d, tying the sender's parameters to the
receiver's masking order; sum-of-uniforms for encryption is Rutile's published idea.

## Decoder-only calculation (Ng/Astra, from Sable's own Table 6; arithmetic re-checked)
Order 3: message decoding 280k of 6,480k = 4.3%. Free decoder leaves 6,200k > 4,348k (order 2).
Order 2: free decoding saves 160k against a 1,917k gap to order 1 (4,348 - 2,431).
So improving the decoder alone cannot buy one higher masking order at equal cost in Sable.

## Verdict
I can explain Scabbard's advantage but cannot name a further sound construction change. Stop.
PARKED LEAD (open, not a candidate): Topaz authors (2026/459, Future Directions) name the quadratic 1-bit
message-decoding compression as their remaining secret-dependent bottleneck. A faster decoder would not remove
Topaz's 33.4 KB ciphertext (128-bit estimated target; ~82% is the NIZK proof). No later result settling it was found.

## Threshold for resuming (Ng/Astra)
Bring back one proposed change to how a sender encapsulates or a receiver decapsulates, the security property that
change buys, and a cost calculation showing the gain survives across the whole KEM.
