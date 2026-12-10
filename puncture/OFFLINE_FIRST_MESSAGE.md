# First message to an offline recipient: prekey pool vs puncturable encryption

Status: PAPER COMPARISON. One candidate named (section 4); unproved, prior art checked with two searches only.
Sources read: Susilo, Duong, Le, Pieprzyk (arXiv 2007.06353) abstract, section 1, Tables 1-2, definitions;
Cini, Ramacher, Slamanig, Striecks (ePrint 2020/1548) section 5 and Table 4; Derler et al. Bloom filter encryption
(abstract and the parameters quoted by Cini et al.); mKyber (Alwen et al., NIST 5th PQC conference, abstract).
Labels: [P] published, [C] my calculation from published figures, [E] my estimate, [M] my earlier measurement.

## Test case
Alice and Carol send to Bob from the same cached public data, with no contact to Bob or a directory. Bob opens
Alice's message, updates, erases. All his remaining secrets are then copied. Required: Alice's recorded ciphertext
stays confidential; Carol's delayed message still opens. Secure erasure, no old backups.

## 1. Baseline: pool of N one-time ML-KEM-768 keys, sender picks one uniformly
- Loss of Carol's message after t consumed keys: t/N. For t = 1,024 and 2^-20: N = 2^30. [C]
- Public data every sender must cache: 2^30 x 1,184 B = 1.27 TB. [C]
- Bob's key generation: 2^30 x 33k cycles = about 3.3 core-hours at 3 GHz. [C from M]
- Bob's secret state: 34 GB as 32-byte seeds, or one seed plus a tree-based puncturable PRF at up to
  log2(N) x 32 B per erased key = 983 KB after 1,024 updates. [C; standard GGM technique, not costed further]
- Sender: 1 encapsulation, 1,088 B + 4 B index. Each key is Category 3, chosen-ciphertext secure. [P]
- A live directory that assigns keys needs N = number of messages (1,024 keys = 1.2 MB, held by the directory;
  sender fetches 1,184 B) with no loss until exhaustion. It buys a factor of 2^20 in public data. Its price is the
  contact before sending that the test case forbids, plus trust that it hands out each key once (PQXDH falls back
  to a reusable last-resort key when one-time keys run out).

## 2. Published puncturable encryption
- Susilo et al. (lattice, tag-based): selective chosen-plaintext security, standard model, LWE. Negligible
  correctness error, so no unrelated loss beyond tag collisions. Bounded number of punctures fixed in advance;
  punctured key grows quadratically in the number of punctures. Asymptotic sizes only: no parameters, no
  implementation, no timings. [P] I did not derive concrete sizes.
- Bloom filter KEM with a lattice IBE (Cini et al., Table 4; Ducas-Lyubashevsky-Prest IBE; m = 1.5e7 filter
  positions, k = 10, built for 2^20 punctures at loss 10^-3) [P]:
  secret key 19.21 GB (80-bit quantum) / 47.15 GB (192-bit); public key 1.62 / 3.78 KB; ciphertext 17.46 / 40.28 KB.
  Sizes only; no timings published. Sender work = 11 IBE encryptions. [C from the construction]
  Loss after 1,024 punctures with these parameters: (1 - e^(-10 x 1024 / 1.5e7))^10 = 2^-105. [C]
  Secret key after 1,024 punctures: at most 10,240 of 1.5e7 identity keys deleted, so still about 19.2 / 47.1 GB. [C]
  Guarantee: chosen-ciphertext security of the Bloom filter KEM in the random-oracle model, CONDITIONAL on the IBE
  meeting a correctness notion the authors say "has not been studied" for these IBEs. Candidate, not theorem.
  Resized by me for this test case (2^-20 after 1,024, k = 10): 40,960 identity keys, about 52 / 129 MB. [C]

## 3. Comparison (t = 1,024 updates, loss target 2^-20 unless stated)
| | Pool, k = 1 | Lattice Bloom filter KEM (as published) | Susilo et al. | Candidate, k = 4 | Candidate, k = 8 |
|---|---|---|---|---|---|
| Sender work | 1 encapsulation [P] | 11 IBE encryptions, untimed | not published | about 1.2x [E] | about 1.4x [E] |
| Ciphertext | 1,092 B | 17.46 / 40.28 KB [P] | not published | 1,472 B [C] | 1,984 B [C] |
| Public data cached by sender | 1.27 TB [C] | 1.62 / 3.78 KB [P] | O(n^2 log^2 q) | 144 MiB [C] | 51 MiB [C] |
| Bob's secret state after 1,024 | 983 KB to 34 GB [C] | 19.2 / 47.1 GB [C] | grows quadratically | under 4 MiB [C] | under 1.5 MiB [C] |
| Loss of unrelated message | 2^-20 | 2^-105 at published size [C] | negligible | 2^-20 | 2^-20 |
| Security | CCA, Category 3 [P] | CCA, conditional, 80 / 192-bit quantum | selective CPA | unproved | unproved |

## 4. Candidate: Bloom-filter redundancy over a shared-matrix key pool
Change to encapsulation: Bob publishes one matrix seed and N vectors t_i = A s_i + e_i. The sender derives k
indices from the message seed, computes ONE u = A^T r + e1 and k values v_j = t_ij^T r + e2_j + Encode(m)
(randomness reuse as in mKyber). Ciphertext = u (960 B) + k x 128 B.
Change to decapsulation: Bob decrypts with any surviving key among the k, re-derives r and the indices, recomputes
u and all k values from public data, compares, then erases all k secrets.
- Why loss falls: Carol fails only if all k of her keys are spent, about (k t / N)^k. So N = k t 2^(20/k):
  2^30 (k=1), 2,097,152 (k=2), 131,072 (k=4), 46,341 (k=8). [C]
- Why Alice survives: all k of her secrets are erased; the copied state holds only other s_i, independent of hers.
- Why Carol survives: one unspent key suffices, and the re-encryption check uses only public data.
- Sender estimate: each extra key adds one noise polynomial, one inner product and one compression, about 2k
  cycles against 34.3k for ML-KEM-768 [E from my profile: ring arithmetic under 3k, noise 3.4k per 7 polynomials].
  Not measured.
- What needs proving: chosen-ciphertext security of the Bloom filter KEM transform when the "IBE" is a key list with
  a shared matrix and reused randomness, with all non-target secrets given to the adversary; and the
  multi-target cost of N keys under one matrix.
- Weaknesses: 51 to 144 MiB of public data per recipient where the IBE route needs kilobytes; any sender can burn k
  keys per message with nothing to rate-limit them (the plain pool has the same problem at 1 key);
  after t far beyond 1,024 the loss rate climbs and Bob must publish a new pool.
- Relation to published work: this is Derler et al.'s Bloom filter KEM with the IBE replaced by a key list, plus
  mKyber's randomness reuse. Both parts are published; I did not find the combination in two searches, which is
  not a novelty claim.

## Decision
The cost that buys the guarantee without a directory is public data: 1.27 TB for the plain pool, kilobytes for an
IBE-based scheme that instead costs Bob tens of GB and the sender 16 to 37 times the ciphertext. The candidate
sits between: about 1.2x to 1.4x sender work and 1.5 to 2 KB ciphertexts for 51 to 144 MiB of public data.
It meets the three stated conditions only as estimates and a proof sketch. Not prototyped.
