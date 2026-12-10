# Prehashing the ciphertext only for the fallback key: round count and security bound

Status: PAPER RESULT. No published theorem covers it verbatim; the missing step is small and already appears as
two game hops in a published proof. On that basis this is a performance observation, not a new primitive.
Sources read: Ta et al. (ePrint 2026/2220) sections 4.2.3, 7.1, A.3, A.5, B.3, C.1; Barbosa and Huelsing,
"The security of Kyber's FO-transform" (ePrint 2023/755) Theorem 1 and Games 1-4; Maram and Xagawa (ePrint
2022/1696) Lemma 1 and section 4 remarks; Kyber team forum post of 6 April 2023 (search extract).

## The change
FIPS 203 Algorithm 18:   K_reject = SHAKE256(z || c, 32)             z || c is 1,120 bytes for ML-KEM-768
Variant:                 d = SHA3-512(c)   [public, each device locally]
                         K_reject = SHAKE256(z || d, 32)             z || d is 96 bytes
Key generation, encapsulation, the public key, the ciphertext and the accepted key are unchanged. A FIPS 203
sender interoperates. The decapsulator is NOT FIPS 203: it returns different keys on rejected ciphertexts and
would fail decapsulation test vectors that include invalid ciphertexts.

## Round calculation (Ta et al.'s schedule and figures; paper estimate)
| | Scheme A-768 | Variant |
|---|---|---|
| Fallback branch | 9 sequential Keccak-f, 9 x 24 = 216 rounds | 96 bytes < 136-byte rate: 1 Keccak-f, 24 rounds |
| Validation branch | 71 | 71 (unchanged) |
| Depth with selection | max(71, 216) + 1 = 217 | max(71, 24) + 1 = 72 |
| Plus opening the key | 218 | 73 |
| Boolean multiplications | 711,679 | 404,479 (my subtraction: -345,600 + 38,400) |
- The paper prints both "R_J = 217" and "fallback branch has depth 216" in C.1; 9 x 24 = 216 is the consistent one.
- After the change the validation branch dominates. It is fixed by the sender's G and PRF calls, so 72 is the
  floor for a FIPS 203 sender under this schedule; further cuts need a different sender (their Scheme B: 35).
- Trust model unchanged: static semi-honest, trusted-dealer preprocessing.

## Closest published theorem
Barbosa and Huelsing, Theorem 1 (QROM), for round-3 Kyber's transform, where H2(c) enters BOTH the accepted key
H(K~, H2(c)) and the fallback F(prfk, H2(c)). Maram and Xagawa's Theorem 1 covers the same transform. Neither is
stated for a transform that prehashes only on rejection, so neither applies verbatim.
The relevant part of Barbosa-Huelsing's proof is modular:
- Game 1: F(prfk, .) -> random function R                         cost Adv_PRF(F)
- Game 3: abort if two decapsulation queries c != c' have H2(c) = H2(c')   cost C (q2 + qdec + 1)^3 / |C_H|
- Game 4: R(H2(c)) -> R'(c)                                         cost 0
Decapsulation queries are classical, so the collision is extracted directly. After Game 4 the fallback is R'(c),
which is exactly where a proof of the standard implicit-rejection transform stands after its own PRF hop.
In round-3 Kyber the second difficulty (H2(c) inside the accepted key, needing the oracle H to be reprogrammed)
is what broke earlier proofs; the variant does not have it.

## The exact missing step
Lemma to write down (my sketch; unreviewed): for any IND-CCA adversary A against the variant,
  Adv_variant(A) <= [bound of the chosen ML-KEM proof] + Adv_PRF(SHAKE256 keyed by z, 64-byte inputs) + Adv_CR(SHA3-512)
obtained by prepending Games 1, 3, 4 above to an ML-KEM proof whose first hop replaces J(z || c) by R'(c).
What has to be checked to make it a theorem:
1. The host proof must isolate that PRF hop. Maram-Xagawa argue the standard-transform theorems carry over to
   Kyber with H(pk) "with trivial changes"; I have not checked a proof written for FIPS 203 itself.
2. SHA3-512 is also ML-KEM's G (64-byte and 33-byte inputs). For the collision hop only collision resistance of
   SHA3-512 is needed, not a separate random oracle; inputs here are 1,088 bytes, so they never coincide with G's.
   A proof that models G as a random oracle must still let the reduction answer 1,088-byte queries.
3. SHAKE256 with a 96-byte input is not used elsewhere in ML-KEM (J: 1,120 bytes; PRF: 33 bytes).
4. Threshold composition: Ta et al. apply their Theorem 12 to Scheme B's own KEM bound, so it appears generic in
   the underlying KEM. I did not re-check its hypotheses for the variant.
5. Properties beyond IND-CCA (binding of key to ciphertext on rejection, robustness) are not covered here.

## Concrete collision term, 512-bit digest
Term: C (q + qdec + 1)^3 / 2^512, with C < 648 (Zhandry's constant as quoted in Maram-Xagawa Lemma 1).
| Combined budget Q = q + qdec + 1 | 512-bit digest | 256-bit digest (round-3 Kyber, Scheme B) |
|---|---|---|
| 2^64 | 2^-310.7 | 2^-54.7 |
| 2^100 | 2^-202.7 | vacuous |
| 2^128 | 2^-118.7 | vacuous |
| Vacuous at | Q = 2^167.6 | Q = 2^82.2 |
Q counts hash queries q and decapsulation queries qdec together (equivalently, qdec negligible beside q).
Classical random-oracle analogue: about q^2 / 2^513. These are bounds on a proof term, not attack costs; no attack
exploiting ciphertext-hash collisions against the fallback key is known to me.

## Prior art
- Round-3 Kyber: KDF(z || H(c)) with a 256-bit digest, in both branches. Removed in ML-KEM.
- Ta et al. Scheme B: fallback KT128(z || d) with a public 32-byte ciphertext digest, in both branches, with a
  changed sender and Category 1 parameters. Same single-block trick; different KEM.
- Ta et al. D.1.1: a trusted Rejector removes the fallback branch entirely (96 rounds reported for 512).
The variant is Scheme A with Scheme B's fallback idea, restricted to rejection and widened to 512 bits. I did not
find it stated for a FIPS 203 sender (the searches behind this were for the theorems, not for this variant).

## Decision
Existing proof steps settle the security question up to a short lemma, so the contribution is a performance
observation about threshold decapsulation (217 -> 72 online rounds, estimated) at the price of FIPS 203
decapsulator conformance. Not a new primitive. No code written.
