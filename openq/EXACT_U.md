# Exact-u variant of ML-KEM-768: does 192 extra ciphertext bytes remove a protected operation? (paper analysis only)

Variant: u sent as 3 x 256 canonical 12-bit coefficients mod 3329 (ct 1,280 B vs 1,088 B); v 4-bit; re-encryption
check and implicit rejection kept; pk 1,184 B.

## Decapsulation paths side by side (P = protected/masked, pub = public)
| Step | Masked ML-KEM-768, Bos et al. 2021/483 | Exact-u variant | Change |
|---|---|---|---|
| Parse u | pub: unpack 10-bit, Decompress | pub: unpack 12-bit, reject any value >= 3329 | moves; new public range check |
| Parse v | pub: unpack 4-bit, Decompress | same | none |
| m' = Compress_1(v - s.u) | P: shared arithmetic + masked 1-bit compression | same | remains |
| G(m' || H(ek)) | P: masked SHA3-512 | same | remains |
| Sample r, e1, e2 | P: masked PRF + masked CBD (7 polynomials) | same | remains |
| u' = A^T r + e1, v' = t^T r + e2 + m' | P: share-wise arithmetic | same | remains |
| Compress u', v' | already absent (Bos compares uncompressed) | absent | none |
| Check u' against u | P: 768 x 2 interval tests, each A2B + MSB, then AND-tree | P: d = u' - u share-wise (linear), random linear combinations down to kappa values, kappa zero tests (kappa ~ 11 for q^-kappa <= 2^-128) | cheaper, still a protected equality check |
| Check v' against v | P: 256 x 2 interval tests (A2B + MSB) | same | remains |
| Combine to one masked bit, select K | P | same | remains |
| Implicit-rejection key J(z || c) (FIPS 203 Alg. 18, computed on every decapsulation, valid or not) | hashes 1,088 B | hashes 1,280 B | +192 B hashed every decapsulation |
| Transmission | 1,088 B | 1,280 B | +192 B sent |

## What disappears
Only the 1,536 per-coefficient A2B+MSB interval tests on u. They are replaced by a published technique for
uncompressed values: reduction of many zero tests to a few by random linear combinations (Bhasin et al. [BDH+21];
D'Anvers et al.; Coron et al. 2021/1615, which requires the combination coefficients to be shared, not public).
No distinct protected operation disappears: the equality check, masked hash, masked sampling, masked arithmetic,
masked message decoding and the v check all remain. Why the baseline needs the interval tests: compression is
lossy, so equality with a compressed public value is an interval membership, which is not linear in the shares.

## Correction after Ng/Astra's read of the full Coron et al. paper (2021/1615, Table 9 and comparison procedure; I have not read the full paper)
Coron et al.'s masked Kyber768 already handles the 768 compressed u coefficients with an arithmetic check and uses
a different method for the 256 v coefficients. So the 1,536 conversions above belong to the Bos comparison path
only; an exact-u design cannot claim those savings against Coron's baseline, which needs no wire-format change.
The 75% split by coefficient count below is a rough estimate, NOT an upper bound.

## Rough size of the saving (published figures; per implementation only)
- Heinz et al. first order (M4): comparison 351k of 2,978k = 11.8%; u is 768 of 1,024 coefficients, so at most
  about 263k = 8.8% if the u part became free (assumes cost proportional to coefficient count; my estimate).
- Bos et al. (M4): comparison 462 / 22,017 / 72,568k of 3,116 / 44,347 / 115,481k at orders 1 / 2 / 3 =
  15% / 50% / 63%. The u share would be up to about 11% / 37% / 47% there. But that implementation's higher-order A2B
  is slow; Bronchain-Cassiers report 16,747 / 24,709k total at orders 2 / 3 (as cited by Scabbard), and Coron et
  al.'s hybrid comparison already targets compressed Kyber. I did not extract comparison shares for those.

## Security points to recheck if u is exact
1. Noncanonical values (3329..4095): must be rejected by a public check before use. A masked comparison mod q would
   accept u + q as equal to u, giving a second encoding of the same ciphertext with the same shared key (ML-KEM's
   key does not hash c): a direct chosen-ciphertext break. (My reasoning.)
2. IND-CPA: exact u is the value before compression, i.e. a plain Module-LWE sample; compression was public
   post-processing, and ML-KEM-768's estimate does not count compression noise (only Kyber512's round-3 argument
   did). I expect no loss; not re-derived.
3. Failure probability: improves (no u-compression error); the 2026/3104 proof would need re-running.
4. Random-combination test: soundness q^-kappa, and combination coefficients must be masked (Coron et al.).
5. Interoperability: no longer ML-KEM; loses FIPS 203 conformance.

## Decision
CLOSED at the paper stage, no implementation. The 192-byte cost is certain; the benefit is a cheaper way to do an
existing protected comparison, and published work (Coron et al.) captures much of it without changing the wire
format. Message decoding, hashing, sampling and re-encryption stay. No evidence it buys a masking order.
