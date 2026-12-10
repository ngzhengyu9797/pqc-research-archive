# Identity-based burn pool: design study (follows BURN_POOL.md section 9)

Status: DESIGN STUDY. Only key extraction has been prototyped (section 5a). Section 3 was rewritten on
2026-12-10 after a fresh AI review found three defects; the rewrite has had no second reader and no human review. All numbers in section 4 come from `params.py` / `scan.py`, which use a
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

## 3. Security (rewritten 2026-12-10 after the fresh AI review of commit f593e4a; mine, unreviewed)
The earlier 3.1 and 3.2 are replaced. The review found three defects: the ideal ciphertext was called uniform
although a compressed uniform ring element is not a uniform bit string; IB4 encrypted a hidden message, so the
outer reduction had no message to watch for; and Dec(C*) can match through the challenger's own G entry, which
the rule "no claimed message, no match" missed. The rewrite starts from the test the outer reduction performs.

Advantage convention, used for every term below: for a game with two cases, Adv(A) = |Pr[A outputs 1 in case 1]
- Pr[A outputs 1 in case 0]|. Hc and the tag are 256 bits. Classical random oracles Hid, Hs, Hc, G.

### 3.0 The test the outer reduction performs
In the burn-pool game let Q be the event "the adversary queries G(m*, x) for some x", m* the challenge message.
The outer reduction B must (i) produce a challenge body without any S* user key, (ii) answer every oracle
query, including Dec(C*), without those keys, and (iii) output 1 exactly when Q happens. For (iii) B must know
m*. So the inner game has to let B choose the message. It does not need two messages: B draws one uniform m0,
has it encrypted, and watches the G list for m0.

### 3.1 Game IB4 (known message, real or ideal) and lemma
Phase 1. The challenger draws four distinct slots S* = (S*_1..S*_4) uniformly, runs KeyGen, and gives the
adversary h, S*, and s2_i for every i not in S*. Hid is a random oracle the adversary can query.
Phase 2. The adversary submits one m in {0,1}^256 and receives (u, v_1..v_4), where
- case 1 (real): r, e1, e2_j <- chi; u = Compress(r h + e1, du);
  v_j = Compress(trunc(r Hid(S*_j) + e2_j) + Encode(m), dv);
- case 0 (ideal): U_0..U_4 uniform in R_q; u = Compress(U_0, du); v_j = Compress(trunc(U_j) + Encode(m), dv).
The ideal body is defined by the same trunc, Encode and Compress applied to uniform ring elements. It is not a
uniform string (at du = 23 some 23-bit values encode no residue mod q). Since trunc(U_j) + Encode(m) is uniform
for every m, the ideal body has the same distribution for every m; that is the only property used later.

Lemma. For every IB4 adversary A there are D1, D2, each running A once plus KeyGen-free simulation, with

    Adv_IB4(A) <= (N_slots - 4) * eps_samp + Adv_dNTRU(D1) + Adv_RLWE(D2)

- eps_samp = E_h[ Delta( (t, Extract_B(t).s2) with t uniform ; (s1 + s2 h, s2) with (s1, s2) <- D_{Z^2N, sigma} ) ],
  the statistical distance for ONE identity between the actual extraction algorithm and forward sampling,
  averaged over KeyGen's h. It is a property of the implemented sampler and is not computed here.
- dNTRU: distinguish KeyGen's h from uniform in R_q.
- RLWE: five samples (a_k, r a_k + e_k), k = 0..4, a_k uniform, one secret r <- chi, errors <- chi, against five
  uniform pairs. (Only 256 x rep coefficients of samples 1..4 are used; the full samples are given to D2.)

Proof. H0 = case 1.
H1: for i not in S*, draw (s1_i, s2_i) <- D_{Z^2N, sigma} and set Hid(i) = s1_i + s2_i h; Hid(S*_j) and all
other Hid points stay uniform. The S* keys are never needed: IB4 has no decryption oracle. Given h the slots
are independent, so a hybrid over the N_slots - 4 revealed slots gives |H0 - H1| <= (N_slots - 4) eps_samp.
H2: h uniform. H1 uses no trapdoor, so D1 runs it on its input: |H1 - H2| <= Adv_dNTRU(D1).
H3: D2 receives (a_k, b_k), sets h = a_0, Hid(S*_j) = a_j, builds the revealed keys from a_0 as in H1 (they do
not depend on a_1..a_4), and on m returns (Compress(b_0, du), Compress(trunc(b_j) + Encode(m), dv)). With
ring-LWE samples this is H2; with uniform b_k it is exactly case 0. Distinct slots give distinct a_j. QED.

### 3.2 Burn-pool theorem for IB-BP (conditional)
Game: section 3 of BURN_POOL.md with user keys s2_i in place of seeds. Corr returns the surviving s2_i, only
after C* has been punctured. Dec(C*) returns accept/reject and the matching slot index, not K. Erasure is
atomic and durable. Adv_IB-BP = |Pr[A = 1 | K real] - Pr[A = 1 | K random]|.

G1. Abort if two distinct Hc inputs collide, if two G queries with equal dc give equal tags, or if a Dec query
C != C* is accepted at a slot whose decoded pair (m_j, dc) the adversary never queried to G. For the last
event: if dc != dc*, G(m_j, dc) is unsampled, probability 2^-256 per slot. If dc = dc*, then (no Hc collision)
the body equals the challenge body and tag != tag*; the only non-adversary entry under dc* is the challenger's
(m*, dc*) with tag*, which therefore cannot match. So after G1 every Dec query other than C* has at most one
claimed message m_g, from the adversary's own list, and Dec(C*) is the one query whose reference entry is the
challenger's. Pr[abort] <= ((q_c + q_D + 1)^2 + (q_G + 1)^2) / 2^257 + 4 q_D / 2^256.

G2. Draw S* at KeyGen and program Hs(u*, H(h)) = S*. Abort if (u*, H(h)) was queried to Hs or addressed by Dec
or Punc before the challenge. For a fixed target u, Pr[u* = u] <= eps_u := (max mass chi puts on
ceil(q / 2^du) consecutive values)^N, because for fixed r the map e1 -> r h + e1 is a translation and each
compressed coefficient has at most ceil(q / 2^du) preimages. Pr[abort] <= (q_s + q_D + q_P) eps_u.
Table rows: ternary, du = 22: (2/3)^1024 = 2^-599; binomial variance 1, du = 23: (3/8)^1024 = 2^-1449;
binomial variance 2 (eta = 4), du = 21: (210/256)^1024 = 2^-292.

Uses. A use of an S* key is: a Dec query reaches a surviving slot i in S* and either the query is C* or it has
a claimed message. The use reveals one bit: Decode(v_j - trunc(u s2_i)) equals m* (for C*) or m_g (otherwise).
With no claimed message and C != C* the slot answer is "no match" without touching the key's value. Dec erases
all four addressed slots whether or not any matched, and Punc erases without a use, so each S* key has at most
one use in the whole game, before or after the challenge: at most 4 bits.

Every observable reaction to C* is a function of those bits: the answer is the first surviving slot whose bit
is 1, or reject. A slot after the first match is erased unused. A body-equal query with another tag, a query
sharing u* with other v_j, and a query on another u whose slot set meets S* are ordinary uses with a claimed
message. Corr is available only after C* is punctured, when no S* key survives.

Until Q, (K*, tag*) is uniform and independent of the rest of the view in both cases: tag* is compared only
inside Dec(C*), whose answer is fixed by the bits. So Adv in G2 <= Pr[Q in G2].

G3[beta], beta in {0,1}^4: the k-th use is answered with beta_k. For fixed randomness G3[beta0] = G2 for the
true (zero-padded) bits beta0, so Pr[Q in G2] <= sum over the 16 beta of Pr[Q in G3[beta]].

B_beta against IB4: take h, S* and the keys outside S* from phase 1; run G3[beta] (all non-S* slots are
computed with real keys; Dec(C*) and every other use are answered from beta); at the challenge draw m0
uniform, submit it, embed the returned body, draw tag*, K* uniform; output 1 iff the adversary queries
G(m0, x). Case 1: identical to G3[beta] until Q, so Pr[1] = Pr[Q in G3[beta]]. Case 0: the body, and hence the
whole view, is independent of m0, so Pr[1] <= q_G / 2^256. Hence Pr[Q in G3[beta]] <= Adv_IB4(B_beta) + q_G/2^256,
with no factor 2, because one known message is watched.

Each abort changes each case's output probability by at most Pr[abort], so the statistical terms carry a
factor 2 under the stated convention. Result, for the B_beta that maximises the right side:

    Adv_IB-BP <= 16 * [ (N_slots - 4) eps_samp + Adv_dNTRU(D1) + Adv_RLWE(D2) + q_G / 2^256 ]
                 + 2 (q_s + q_D + q_P) eps_u
                 + ( (q_c + q_D + 1)^2 + (q_G + 1)^2 ) / 2^256
                 + 8 q_D / 2^256

At N_slots = 131,072 and 2^64 queries of each kind the last three lines total about 2^-125.7; the first line is
16 * 131,068 * eps_samp = 2^21 eps_samp plus the two computational terms.

What the inequality is conditional on, in the order a reader meets it:
1. eps_samp has no value. If the extraction were the ideal sampler at the sigma of `params.py` (smoothing
   epsilon 2^-64), the standard bound would be about 2 * 2^-64 per identity, so the term would be about 2^-42.
   The floating-point fast Fourier sampler actually used has no such analysis here. This is the first step
   without support, and the factor 2^21 in front of it is the price of the pool size and the bit guessing.
2. dNTRU for this key distribution at q about 2^23, and ring-LWE with five samples and secret from chi, are
   assumptions with symbolic advantages; section 4's figures are a cost model, not a bound.
3. Classical random oracles; atomic durable erasure; single challenge; S* enters only through Hs programming.
4. The argument has had no reader other than its author.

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
  step; it runs once, offline. Measured in section 5a: about 2.2 core-hours in Python.

## 5a. Extraction measured (2026-12-10; prototype, `extract/`)
Question: what the receiver pays for a 2,944-byte public key. Method: tprest/falcon.py at commit 5145a81
(pure Python fast Fourier sampler), modulus changed to 8,380,417, N = 1024, one NTRU key, 512 identities
Hid(i) from SHAKE256, every output checked for s1 + s2 h = Hid(i) mod q. Intel Xeon Platinum 8259CL 2.5 GHz,
Python 3.10, one core. Raw output: `extract/result_*.json`.

| | sigma of `params.py` (smoothing epsilon 2^-64) | Falcon-1024 ratio |
|---|---|---|
| sigma | 5,533 | 4,397 |
| Time per extraction, mean / median / max | 60.6 / 60.1 / 103.9 ms | 62.9 / 61.7 / 141.2 ms |
| 131,072 extractions, one core (extrapolated) | 2.20 h | 2.29 h |
| s2 standard deviation, largest coefficient | 5,538; 25,687 | 4,399; 21,538 |
| Encoded s2, Rice code, mean (min to max) | 1,873 B (1,863 to 1,882), k = 12 | 1,824 B (1,809 to 1,842), k = 11 |
| Gaussian entropy of s2 (lower limit for this sigma) | 1,854 B | 1,811 B |
| Fixed 16-bit coefficients | 2,048 B | 2,048 B |
| 131,072 encoded keys | 234.1 MiB | 228.0 MiB |
| Preimage norm / (sigma sqrt(2N)), mean and max | 1.000, 1.038 | 1.000, 1.051 |
| Decryption check, 64 keys, rows 1 and 2 of section 4 | 0 bit errors; noise RMS 0.135 and 0.140 of q/4 | 0 bit errors; 0.115 and 0.119 |

The 1,925 B assumed in section 4 was 52 B too high: the measured mean is 1,873 B, so the state is 234.1 MiB,
not 241 MiB. One NTRU key generation took 92 s (15 attempts) in this Python code. The tree build is 0.19 s.

Limits of this measurement:
- Pure Python with floating point; a C implementation should be far faster, by a factor I did not measure.
- Not constant time, and not the key generator of any specification: f and g are rounded continuous Gaussians.
- For the wider sigma I regenerated the base sampler's 72-bit cumulative table for leaf width 2.237; Falcon's
  own table stops at 1.8205. The rejection step's precision at this width is unchecked.
- Nothing here gives eps_samp. The norm ratio and the 64 decryptions show the outputs are short preimages
  that decrypt, not that their distribution is close to the ideal one.
- The Rice code is a simple sign, 11 or 12 low bits, unary rest; variable length, so erasable storage needs an
  index or padding to the maximum (1,882 B seen in 512 samples; no bound proved).
- Enc and Dec were not timed; the decryption check is a correctness check in Python only.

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
