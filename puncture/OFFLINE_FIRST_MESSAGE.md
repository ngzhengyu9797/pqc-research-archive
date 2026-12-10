# First message to an offline recipient: prekey pool vs puncturable encryption

Status: PAPER COMPARISON, TWO PASSES. Section 4 as first written had a gap (slot indices derived from the secret
seed); section 5 replaces it. Candidate still unproved; decision pending.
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

## Decision after the first pass (superseded by section 5)
The cost that buys the guarantee without a directory is public data: 1.27 TB for the plain pool, kilobytes for an
IBE-based scheme that instead costs Bob tens of GB and the sender 16 to 37 times the ciphertext. The candidate
sits between: about 1.2x to 1.4x sender work and 1.5 to 2 KB ciphertexts for 51 to 144 MiB of public data.
It meets the three stated conditions only as estimates and a proof sketch. Not prototyped.

## 5. Second pass: specified four-slot construction
Additional sources read: Alwen, Hartmann, Kiltz, Mularczyk, Schwabe (ePrint 2022/1046) sections 2-4, 7, Tables 1, 4.
Bloom filter KEM experiment as restated in Cini et al. section 5 (I did not open the Springer text of section 2.4).

### 5.1 Layout and slot identification
Pool: matrix seed rho, N = 131,072 vectors t_i (1,152 B each), digest h of the whole pool cached by senders.
Encapsulation:
  m random 32 B;  (r, e1, K') = G1(m, h);  u = Compress(A^T r + e1)              960 B
  (i_1..i_4) = Slots(H_s(u, h)): four DISTINCT indices in [N]                    0 B (derived, not sent)
  for j = 1..4:  e2_j = PRF(G1 seed, j);  v_j = Compress(t_ij^T r + e2_j + Encode(m))   4 x 128 B
  ciphertext = u || v_1 || v_2 || v_3 || v_4 = 1,472 B;   K = H(K', ciphertext)
Decapsulation:
  1. slots = Slots(H_s(u, h)), from the ciphertext alone, before any secret is touched.
  2. If no slot secret survives: reject. Otherwise take the first surviving slot j, m' = Decode(v_j - s_ij^T u).
  3. Recompute u' and all four v' from m' and public data. If (u', v'_1..v'_4) != ciphertext: reject, erase nothing.
  4. Output K, then erase the secrets of all four slots.
- The fix to the archived gap: slots are a function of u, not of the secret seed. This is the pattern of Derler
  et al.'s construction, where the filter positions are hashed from the randomness-only ciphertext part.
- Binding: the slots are determined by u, and step 3 checks u and every v_j against one m'. A ciphertext with any
  component altered is rejected before erasure, whichever slot was used (up to the decryption-failure term), so
  the outcome does not depend on which slots happen to survive.
- Rejection is explicit. An implicit-rejection secret would be part of the exposed state.
- Replaying Alice's ciphertext after processing finds no surviving slot and is rejected.
Updated estimates: ciphertext 1,472 B (unchanged; no index bytes). Sender about 39k cycles against 34.3k,
1.1x to 1.3x [E]: -7.8k pool digest cached instead of hashing a public key, +5k for hashing u, +2.5k per extra
slot (one noise polynomial, one inner product, one compression). Receiver: one decryption plus the four-slot
re-encryption, about the same as the sender plus 3k [E]. None measured.

### 5.2 Existing multi-recipient KEM used directly (four slots as four recipients)
Alwen et al., Kyber768 on Haswell, same machine [P]: Kyber encapsulation 64,288 cycles, 1,088 B.
mKEM: 77,204 cycles and 2,177 B for one recipient; 111,080 / 2,434 B for two; 384,240 / 4,490 B for ten.
Marginal cost per extra recipient: 34,145 cycles and 257 B [C]. Four recipients: about 179,600 cycles = 2.8x
Kyber768, and 2,948 B [C], plus about 9 B if slot indices are sent.
- Their Theorem 2 (QROM) gives chosen-ciphertext security with ADAPTIVE corruptions: the challenge recipients stay
  uncorrupted, every other key may be exposed after the challenge. That is exactly Alice's situation, so the
  published theorem covers Alice's secrecy when the four slots are treated as recipients.
- The price of that theorem is their compiler: every recipient has a left and a right key and the sender
  encrypts to both, which is where the doubled bytes and most of the marginal cycles go (my reading of Fig. 5
  and Table 4). They state that proofs without corruptions do not adapt, and that they know no attack.
- What direct use does not give: each recipient checks only its own component. A ciphertext with one slot
  replaced is still accepted through another slot, so the whole ciphertext is not bound, and nothing in the
  scheme says which slots to erase.
What the section 5.1 construction adds:
 (a) slots derived from u, (b) one validity check over all four slots before erasure, (c) no left/right doubling.
Which published theorem applies to it: none verbatim. Theorem 2 needs corruption-secure one-wayness, which the
undoubled scheme is not proved to have.

### 5.3 What is exposed after erasure (Bloom filter KEM experiment)
Experiment (as restated by Cini et al.): adversary gets the public key and a challenge ciphertext, may query
puncturing and decapsulation (not on the challenge), and may corrupt the secret key once the challenge has been
punctured.
Exposed state: every unspent slot secret (or the tree seeds that derive them), the public pool, any pool-signing
key. Not present: a master secret (none exists), a rejection secret (explicit rejection), Alice's four slot
secrets, Alice's session key.
- Tree seeds: with a GGM tree Bob keeps one seed per maximal subtree with no spent leaf and erases every ancestor
  of a spent leaf (the root at the first update). A spent leaf is reachable only through erased ancestors;
  this is the standard punctured-PRF argument and needs the tree's generator to be pseudorandom. Simpler
  alternative with the same exposure: store 131,072 independent 32-byte seeds (4 MiB) and delete four.
- Alice under shared randomness, argument sketch [unreviewed]:
  1. Honest slots are a random-oracle output on u, independent of the pool. The reduction picks four slots before
     key generation, generates all other keys itself (so it can hand them over on corruption), and places the
     challenge keys in those four slots. This avoids the commitment problem without the doubling, at no loss in N.
  2. It programs H_s(u*, h) to those slots; this fails only if u* was queried before (spreadness of u).
  3. What remains is one-wayness of the four-recipient encryption with shared randomness and no corruptions,
     the published multi-recipient Kyber result that Alwen et al. build on.
  4. Chosen-ciphertext security then needs the Bloom-filter-KEM version of the FO transform (Derler et al.; Cini
     et al.), whose conditions (separable randomness, publicly checkable puncturing, spreadness, correctness) I
     have matched by inspection only. That theorem is in the classical random-oracle model.
  Not covered: quantum random-oracle model; a written proof of steps 1 to 3.
- Carol's 2^-20: P(all four of her slots lie in the spent set S) = C(|S|,4)/C(N,4) <= (|S|/N)^4 = 2^-20.0 for
  |S| <= 4,096, N = 131,072. Assumptions:
  1. Carol is honest with fresh randomness and H_s behaves as a random oracle, so her slots are uniform.
  2. The ciphertexts Bob accepted before hers were generated without knowledge of hers. The bound then holds
     for any spent set of that size, even one chosen maliciously in advance.
  3. At most 1,024 ACCEPTED ciphertexts so far; rejected ones erase nothing.
  4. No pool replacement in between; decryption failure (about 2^-164 per component) ignored.
  If assumption 2 fails the bound fails badly: someone who sees Carol's delayed ciphertext can grind about 2^15
  values of u per slot and get four valid ciphertexts accepted first, erasing all her slots [C]. The plain pool
  has the same weakness with one ciphertext. Confidentiality is unaffected; delivery is.

### 5.4 Trade-off against direct use
| Four slots, pool of 131,072 | Alwen et al. used directly | Section 5.1 |
|---|---|---|
| Ciphertext | 2,948 B (+9 B indices) [C from P] | 1,472 B [C] |
| Sender | 2.8x Kyber768, same machine [C from P] | 1.1x to 1.3x [E] |
| Alice's secrecy after exposure | Theorem 2, QROM [P] | sketch, classical ROM |
| Whole-ciphertext check before erasure | no | yes |
| Pool entry | 1,184 B | 1,152 B |
The published construction does not give the same trade-off: it buys a proved guarantee with about twice the
bytes and, if my estimate holds, more than twice the sender work. The open performance question is the
per-slot cost without the doubling and without per-recipient key hashing; no published benchmark measures it.

## 6. Third pass
The classical random-oracle argument is in FOUR_SLOT_PROOF.md. It supersedes the sketch in 5.3 and drops the
ciphertext hash from the key derivation in 5.1 (K is read from G(m, h)). Layout and sender estimate unchanged.
