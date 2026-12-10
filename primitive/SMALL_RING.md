# Smaller-ring Module-LWE at ML-KEM-768's level: one-page feasibility (2026-12-10)

Question: can a smaller ring give a specific security advantage at ML-KEM-768's target level while keeping
encapsulation and decapsulation close to its speed? No code for a new KEM was written.

Legend: [M] measured here (pinned core, median cycles, liboqs AVX2, Xeon 8259CL). [E] my estimate.
[S] claim taken from the cited source, not reproduced.

## The three designs

| | ML-KEM-768 | Espada "medium" (closest published) | Proposed alternative ("half-tower") |
|---|---|---|---|
| Problem | Module-LWE | Module-LWR | Module-LWE |
| Ring degree n, rank | 256, 3 | 64, 12 [S] | 128, 6 |
| Modulus, noise | 3329, CBD eta=2 | 2^15, p=2^13, CBD eta=3 [S] | 3329, CBD eta=2 |
| Message carried as | 1 ring element, 1 bit/coeff | 1 element, 4 bits/coeff [S] | 2 ring elements, 1 bit/coeff (secret has 2 columns) |
| Core-SVP (classical / quantum) | 183 / 166 [E, pq-crystals script] | PQ >= 128 [S] | 183 / 166 [E] (same LWE dimension, q, noise) |
| Decryption failure | 2^-165.2 [E] | 2^-167 [S] | 2^-165.2 [E] (identical per-coefficient noise law) |
| Public key / ciphertext (bytes) | 1184 / 1088 | 1280 / 1304 [S] | 2336 / 1088 [E] |
| Uniform matrix coefficients | 2,304 | 9,216 | 4,608 |
| Encapsulation | 34.8k [M] | 215k vs Kyber 53k on i7-6600: 4.1x [S] | ~56k, 1.6x [E] |
| Decapsulation | 44.5k [M] | 210k vs Kyber 40k: 5.3x [S] | ~58k, 1.3x [E] |

Rudraksh (arXiv 2501.13799, Table 1) explored n = 32/64/128 with ranks 21/9/4, but only at Category 1 and for
hardware with ASCON; it has no Category 3 parameter set, so Espada is the closest published comparison.
Espada is slow because it uses a power-of-two modulus (no NTT) and more pseudo-random data, not because of n = 64 alone.

## Which security property improves, and the evidence

Property: the alternative does not rely on the top step (degree 128 -> 256) of the ring tower.
- Evidence 1 (reduction, my derivation; the general form is Peikert-Pepin 2019, of which I read the abstract and slides only):
  write a = a_even(Y) + X a_odd(Y), Y = X^2. The even half of a degree-256 sample b = <a,s> + e is a degree-128,
  rank-6 sample with uniform a' = (a_even, Y a_odd), secret (s_even, s_odd), same coefficient noise.
  So breaking the rank-6 degree-128 problem breaks ML-KEM-768's problem (given 6 instead of 3-4 samples; a factor 2
  hybrid loss for the 2-column key). The converse is not known. The alternative is "no weaker", not "stronger".
- Evidence 2: CIRG statement of 30 Nov 2026: attack time n^(poly(k) log n); speed-up is asymptotic in the degree n;
  it already exceeds 2^1000 quantum operations for ML-KEM-512. Halving n makes a galactic attack more galactic.
- No known attack, classical or quantum, costs less against ML-KEM-768 than against the alternative. Core-SVP is identical.
Conclusion: the advantage is a one-way hedge with no measurable margin today.

## What happens to decryption failure

A degree-n element carries n coefficients; the shared secret needs 256 bits.
- 2 bits per coefficient at q = 3329: failure 2^-42.5 (2^-47.9 with 6-bit v) [E]. Unusable.
- 2 bits per coefficient at q = 7681: failure 2^-218 but core-SVP drops to 164/148; restoring it needs rank 7
  (197/179, failure 2^-190, pk 1488, ct 1328, 6,272 matrix coefficients) [E].
- Two ring elements at 1 bit per coefficient (the proposed alternative): failure unchanged, public key doubles.
  This is FrodoKEM's multi-column layout, not a new idea.

## Where the extra matrix arithmetic shows up

ML-KEM-768 profile [M]: PKE encrypt 23.0k; matrix expansion 12.2k; 7 noise polynomials 3.4k; hash of public key 7.8k;
reject-key hash 7.7k; ALL ring arithmetic (NTT of 3, 4 inner products, 4 inverse NTT) about 2.8k (8% of encapsulation).
Keccak is 58% of encapsulation and 65% of decapsulation (perf samples).
- Ring arithmetic at n = 128, rank 6: about +1k cycles in each of encapsulation and decapsulation [E]. Negligible.
- Matrix expansion scales with 768^2/n coefficients: +12.2k at n = 128, +36.6k at n = 64 with the same SHAKE128 code [E],
  paid once in encapsulation and once in decapsulation (re-encryption).
- Hashing the doubled public key: +7.6k in encapsulation only [E].
- Totals [E]: n = 128: 34.8 + 12.2 + 1 + 7.6 = 55.6k (1.6x) / 44.5 + 12.2 + 1 = 57.7k (1.3x).
  n = 64, rank 12, 4 columns: about 34.8 + 36.6 + 2 + 23 = 96k (2.8x) / 83k (1.9x).
- AES-256-CTR instead of SHAKE128 for the matrix [M keystream: 4.7k / 9.4k / 15.5k for 2,304 / 4,608 / 9,216 coefficients;
  rejection about 1 cycle per coefficient, E]: n = 128 falls to about 45k (1.3x) / 47k (1.06x). The same swap makes
  ML-KEM itself faster (it is the withdrawn Kyber-90s idea), so it is not an advantage of the smaller ring.

## Stop rule

Astra's rule: stop if the best conclusion is "less ring structure feels safer"; continue only with a defensible
security advantage AND a construction idea beyond degree and rank that preserves speed.
- Security: slightly better than a feeling (a one-way reduction), but no attack separates the two designs.
- Construction: nothing beyond degree, rank, the FrodoKEM column layout and a faster generator. All published.
Verdict: STOP. The cost of removing ring structure is the size of the uniform matrix; that is information-theoretic
for a uniform matrix and no arithmetic trick removes it.

## Finding worth keeping

ML-KEM-768's lattice arithmetic is about 3k of 35k cycles. "Close to ML-KEM speed" is therefore a budget set by
hashing and seed expansion: a primitive on a different assumption could spend several times ML-KEM's arithmetic and
still be close, provided its public randomness and hashed bytes stay near 1-2 KB. HQC-3 fails that on both counts
(146k of multiplication, 13.5 KB hashed or expanded).

Reproduce: mlkem_profile.c, prg.c, smallring_est.py (run from ext/security-estimates), smallring_est.out.
