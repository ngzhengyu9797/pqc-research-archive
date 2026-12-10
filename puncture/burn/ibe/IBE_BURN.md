# Identity-based burn pool: design study (follows BURN_POOL.md section 9)

Status: DESIGN STUDY. Nothing here is implemented. The lemma in section 3 was written by one AI and has had no
second reader and no human review. All numbers in section 4 come from `params.py` / `scan.py`, which use a
Gaussian tail for failures and a hand-written core-SVP formula (primal uSVP only), not the lattice estimator and
not an exact failure computation. I could not open the full text of ePrint 2020/1548, 2014/794 or 2026/1449
(human-verification page); statements about them rest on abstracts and on the figures already recorded in
`../../OFFLINE_FIRST_MESSAGE.md`.

## 1. Result in short
Replacing the 131,072 independent ML-KEM-type public keys with one NTRU-lattice identity-based master key
(Ducas-Lyubashevsky-Prest type, slot number = identity) works on paper, and the burn-on-attempt theorem carries
over with a short lemma. It is a trade, not a win over the pool on every axis:

| | Burn pool (BURN_POOL.md) | Identity-based burn pool (estimate) |
|---|---|---|
| Public key | 144 MiB | about 2.9 kB |
| Receiver secret state | 4 MiB of seeds | about 240 MiB of user keys |
| Ciphertext | 1,504 B | about 3.4 to 4.3 kB |
| Weakest lattice side, classical core-SVP | about 181 bits (ML-KEM-768 level) | about 113 to 124 bits at N = 1024 |
| Assumptions | module-LWE | decision NTRU + ring-LWE with a 23-bit modulus |
| Key generation | 131,072 seed expansions | 131,072 Gaussian preimage samplings (not timed; Falcon-1024-class signing each) |

Compared with the published lattice Bloom filter KEM (Cini et al. Table 4, same identity-based scheme, sizes as
recorded in OFFLINE_FIRST_MESSAGE.md: ciphertext 17.46 / 40.28 kB, chosen-ciphertext security conditional on a
correctness notion "not studied" for these schemes) the gain would be a ciphertext roughly ten times smaller and
a chosen-ciphertext bound that needs no correctness notion at all, because burn-on-attempt never re-encrypts.
That comparison is the realistic claim. It does not beat ML-KEM.

## 2. Scheme IB-BP
Ring R_q = Z_q[x]/(x^N + 1), N = 1024, q = 8380417 (the ML-DSA prime, as in ePrint 2026/1449). chi is a small
error distribution. Hid, Hs, Hc, G are hash functions modelled as random oracles.

- KeyGen: generate an NTRU key h = g/f with trapdoor basis B as in Ducas-Lyubashevsky-Prest. For every slot
  i in [N_slots] compute t_i = Hid(i) and sample a short (s1_i, s2_i) with s1_i + s2_i h = t_i using B. Store
  s2_i for all i. **Erase B and all s1_i.** Public key: h.
- Enc: m <- {0,1}^256; r, e1 <- chi^N; u = Compress(r h + e1, du). S = Hs(u, H(h)) = four distinct slots.
  For j = 1..4: e2_j <- chi, v_j = Compress(trunc(r Hid(S_j) + e2_j) + Encode(m), dv), where trunc keeps the
  256 x rep coefficients that carry the message (rep = 1, or rep = 4 as a repetition code).
  dc = Hc(u, v_1..v_4, H(h)); (K, tag) = G(m, dc). Ciphertext (u, v_1..v_4, tag).
- Dec: exactly burn_dec of BURN_POOL.md section 2 with slot decryption m' = Decode(v_j - trunc(u s2_i)):
  try surviving slots until the tag matches, then erase all four user keys whether or not any matched.

The sharing of r across identities is not new: pairing-based Bloom filter encryption shares g^r (Derler et al.;
Goeth et al. CCSW 2023 describe the ciphertext as "IBE encryptions sharing the same randomness"), and the
ciphertext sizes in Cini et al. Table 4 are about (k+1) ring elements, which is consistent with one shared u
(my inference from the sizes; I did not read the table's derivation).

## 3. Security
### 3.1 Lemma (four identities, shared randomness, identities fixed in advance)
Game IB4: the challenger picks four distinct slots S* uniformly, runs KeyGen, and gives the adversary h, every
user key s2_i with i not in S*, and (u*, v*_1..v*_4) which is either an encryption of a uniform m under S* or
uniform. Hid is a random oracle. Then

    Adv_IB4 <= N_slots * eps_samp + Adv_dNTRU + Adv_RLWE(N, q, chi; one secret, N + 4*256*rep coefficients)

where eps_samp is the statistical distance per extraction defined in step 1, dNTRU is distinguishing h from
uniform for the key generator used, and the ring-LWE instance has uniform a_0..a_4 and secret r.

Proof.
1. Program Hid forwards. For i not in S*, sample (s1_i, s2_i) from the discrete Gaussian D_sigma on Z^2N and
   set Hid(i) = s1_i + s2_i h. For i in S*, set Hid(i) = t_i uniform. Because the real h has a basis B with
   sigma >= eta_eps(Z^2N) * ||B~||, sigma is above the smoothing parameter of the lattice
   {(x, y) : x + y h = 0}, so Hid(i) is within statistical distance eps of uniform and the pair, given Hid(i),
   is distributed as D_sigma on the coset, which is what the ideal preimage sampler outputs
   (Gentry-Peikert-Vaikuntanathan, preimage sampleable functions). eps_samp bounds this plus the distance
   between the ideal and the actual sampler. Hid is deterministic, so each identity gets one preimage. The four
   keys in S* are never produced: the game never hands them out. The trapdoor is no longer used.
2. Replace h by uniform a_0. The game is now efficient without a trapdoor, so a difference is a dNTRU
   distinguisher. (The step-1 sampling code is kept as is; this hop is computational, no smoothing claim for
   uniform h is needed.)
3. Now (a_0, t_S*1..t_S*4) are five uniform ring elements and (r a_0 + e1, r t_S*j + e2_j) are five ring-LWE
   samples with one secret; trunc and Compress are public post-processing. Replace them by uniform; then
   v*_j masks Encode(m) with uniform values and the two cases are identical. Distinct slots are needed here:
   a repeated slot would give two samples with the same a, which is why Hs rejects duplicates. QED.

Honest limits of the lemma: it is selective (S* fixed before KeyGen), which is all the burn-pool proof uses;
Hid is programmed on all N_slots points, which is fine only because the identity space is the fixed list of
slots; dNTRU for Falcon-type key distributions with q about 2^23 is an assumption with less study than
module-LWE; eps_samp needs the sampler's Renyi/statistical analysis for the chosen sigma and is not computed.

### 3.2 Theorem transfer (claimed, not re-derived line by line)
Sections 3 to 5 of BURN_POOL.md use the slot keys only through Adv_P4, the four-recipient shared-randomness
game with S* programmed into Hs(u*). Substituting IB4 for P4:

    Adv_IB-BP <= 16 (Adv_IB4 + q_G/2^256) + (q_s+q_D+q_P) 2^-Hmin(u) + hash-collision terms of BURN_POOL.md

The 4 q_X / 2^256 seed term disappears (there are no key seeds); eps_samp takes its place inside Adv_IB4.
Hmin(u) for this ring and compression is not computed here. Two points need a reviewer's eye: (a) Corr must
return only the stored s2_i, which is what the simulation in step 1 has; (b) all user keys come from one
trapdoor, so the "each key used at most once" argument must hold per identity, which it does because Dec
touches user keys only.

Decoding failures again do not enter the bound. That matters more here than for ML-KEM: published attacks use
decryption failures of NTRU-type schemes to recover keys, and here each user key answers at most one query.

## 4. Parameters (heuristic; reproduce with `python3 params.py` and `python3 scan.py`)
Sampler width as in Falcon, sigma = 1.17 sqrt(q) * eta; my formula gives 210 for Falcon-512 against the
specified 165.7 (I used a smaller smoothing epsilon), so it overstates noise and key size by about a quarter. Anchors for the hardness formula:
ML-KEM-768 block size 624 (published about 625); Falcon-512 forgery 384 (specification 411), key recovery 484
(specification 458). Treat every figure as plus or minus 10%.

N = 1024, q about 2^23, smallest ciphertext with per-slot failure below 2^-30:

| chi | rep | du, dv | per-slot failure | ring-LWE block size | classical / quantum core-SVP bits | ciphertext | user key | 131,072 keys |
|---|---|---|---|---|---|---|---|---|
| uniform {-1,0,1} | 1 | 22, 4 | 2^-37.5 | 388 | 113 / 103 | 3,360 B | 1,925 B | 241 MiB |
| centred binomial, variance 1 | 1 | 23, 4 | 2^-32.2 | 400 | 117 / 106 | 3,488 B | 1,925 B | 241 MiB |
| centred binomial, variance 2 | 4 | 21, 3 | 2^-44.4 | 424 | 124 / 112 | 4,256 B | 1,925 B | 241 MiB |

Trapdoor side at N = 1024: forgery block size about 896, key recovery about 978 (far above the encryption side).

Findings:
- The encryption side is the weak side. The noise term is sqrt(N) * sigma_user * sigma_chi against q/4, and
  sigma_user grows like sqrt(q), so chi must stay tiny relative to q. How many bits the 2^-30 failure target
  buys over a 2^-128 target was not computed.
- N = 512 is not usable: about 41 to 48 bits by this formula for q between 2^21 and 2^23. This agrees with the
  2014 "80-bit" label of Ducas-Lyubashevsky-Prest only under the estimates of that time.
- u can barely be compressed (0 to 3 bits per coefficient), because its rounding error is multiplied by the
  large user key. u is 2.6 to 2.9 kB of the ciphertext.
- Reaching ML-KEM-768-level security would need N = 2048 or a module variant; not explored.
- q = 2^20 with rep = 4 reaches 135 bits but only with failure 2^-30.6 at a 4.6 kB ciphertext.

## 5. Costs carried over, and new ones
- Everything in BURN_POOL.md section 7 still applies: one-packet kill of a ciphertext in transit, pool
  exhaustion by random packets, and key reuse on rollback, crash before erase, or concurrent decapsulation.
- New: the receiver stores about 240 MiB that must be erasable four keys at a time; the pool stored 4 MiB.
- New: the master trapdoor must be destroyed after KeyGen. Keeping it (to extract lazily) would remove forward
  secrecy entirely. An offline holder of the trapdoor who issues batches per time period is the known
  time-based Bloom filter KEM idea and would need its own analysis.
- New: Gaussian sampling for 131,072 identities at KeyGen is the only floating-point or sampler-sensitive
  step; it runs once, offline.

## 6. Novelty assessment
Low to moderate, same character as the burn pool: identity-based Bloom filter KEMs, their lattice
instantiation, and shared randomness across identities are all published. What I did not find published is
the burn-on-attempt transform applied to them, with (i) no correctness assumption on the identity-based
scheme and (ii) a ciphertext of 3.4 to 4.3 kB instead of 17 to 40 kB. My search was two queries, and the two
2026 papers flagged in BURN_POOL.md remain unread in full. A cryptographer may again call this a corollary.

## 7. If this is taken further
1. Second reader for section 3, especially step 1's sampler term and the transfer in 3.2.
2. Replace `params.py` with the lattice estimator and an exact failure convolution; add dual/hybrid attacks.
3. Prototype with the ML-DSA modulus at N = 1024 and time KeyGen, Enc and Dec.
4. Read the full text of Cini et al., Goeth et al. and ePrint 2026/1449 for overlap.
