# Identity-based burn pool: design study (follows BURN_POOL.md section 9)

Status (updated 2026-12-11): DESIGN STUDY. Key extraction is prototyped in Python (section 5a); Enc and Dec are
not implemented or timed. Section 3 was rewritten three times on 2026-12-10 after AI reviews (commits f593e4a,
5f186ac, b0a289e). Two fresh AI readers have since reported: `REVIEW_IBE_R1_fresh_reader.md` (the sampler bound of
3.7 to 3.11 holds after a stated narrowing, conditional on the stated arithmetic assumptions and on unverified
checker code) and `REVIEW_IBE_R2_C3_fresh_reader.md` (the constants of the centre-error bound C3 hold under the
stated rounding model). Sections 4b and 4c (honest decoding failure) have had three AI readings: two by Astra 6.3
(`REVIEW_IBE_R3_...`, `REVIEW_IBE_R4_...`) and one fresh reader (`REVIEW_IBE_R5_reliability_fresh_reader.md`: no
wrong inequality, corrections of wording and rounding only). The outer theorem of 3.2 has had one fresh AI reader at tag
`ibe-burn-review-r4` (`REVIEW_IBE_R6_outer_theorem_fresh_reader.md`: both displayed bounds hold after corrections
to the proof text, which are applied in 3.2). Those were the displays at r4. On 2026-12-13 the sampler hop was
moved before the bit guessing (sharper displays, checked independently by Astra 6.3) and a focused fresh reader
checked the reordered proof and the G1 wording at tag `ibe-burn-review-r5`
(`REVIEW_IBE_R7_ordering_G1_fresh_reader.md`: no error, one gap closed afterwards, no term changed).
Sections 4a and 5a have had no independent reader. Nothing here has had human review. Section 4 uses `params.py` / `scan.py` (Gaussian tail,
hand-written primal core-SVP formula); it is superseded for security by the pinned lattice-estimator run in 4a and
for honest failures by the bounds in 4b. I could not open the full text of ePrint 2020/1548, 2014/794 or 2026/1449
(human-verification page); statements about them rest on abstracts and on the figures already recorded in
`../../OFFLINE_FIRST_MESSAGE.md`.

## 0. Goal and baseline (stated by Ng, 2026-12-11)
Broader goal: a practical, original improvement in post-quantum security. This project: add forward secrecy for
offline first messages, that is (R1) keep one reusable public key, (R2) erase the ability to decrypt a processed
ciphertext, (R3) continue receiving messages through surviving slots. Baseline: plain ML-KEM with a reusable key.

| | ML-KEM-768, reusable key (baseline, FIPS 203) | Burn pool (BURN_POOL.md) | IB-BP (this note) |
|---|---|---|---|
| Public key | 1,184 B | 144 MiB | about 2.9 kB |
| Receiver secret state | 2,400 B | 4 MiB of seeds | 228 to 234 MiB (5a) |
| Ciphertext | 1,088 B | 1,504 B | 3,360 to 4,256 B (4b rows) |
| Classical core-SVP proxy | about 181 bits | about 181 bits | 108.6 to 120.9 bits (4a, smallest beta) |
| Processed ciphertext after later state copy | decryptable | not decryptable (theorem, one AI review) | not decryptable (3.2, conditional, see status) |
| Implemented | yes | prototype | key extraction only |

Against the requirements:
- R1: met by IB-BP. The burn pool has one public object but it is 144 MiB.
- R2: met on paper only, and only if erasure is atomic, durable and never rolled back (BURN_POOL_REVIEW.md).
- R3: met but finite. A fresh ciphertext finds all four slots spent with probability at most (|S|/N)^4, which is
  2^-20 after 1,024 processed ciphertexts (4,096 spent slots of 131,072; OFFLINE_FIRST_MESSAGE.md section 5).
  Anyone who can inject a packet can spend a ciphertext's slots.
- Cost against the baseline: about 3 to 4 times the ciphertext, about 230 MiB of receiver state, and about 60 to
  72 bits less in the core-SVP proxy. "Practical" and "original" are not established: nothing end-to-end is
  implemented, and the novelty assessment (section 6) is unchanged.

## 1. Result in short
Replacing the 131,072 independent ML-KEM-type public keys with one NTRU-lattice identity-based master key
(Ducas-Lyubashevsky-Prest type, slot number = identity) works on paper, and the burn-on-attempt theorem carries
over with a short lemma. It is a trade, not a win over the pool on every axis. The table below is the first
estimate of 2026-12-10; section 0 has the current figures (state 228 to 234 MiB measured, 108.6 to 120.9 bits from
the lattice estimator, extraction timed in 5a).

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
After the bit guessing of 3.2 the task is to bound Pr[Q] in a game where no S* user key is used. Q is an event
in a game the simulator runs with a message it drew itself, so every hop below is a bound on the probability of
that one event. No standalone indistinguishability lemma for the four-identity ciphertext is claimed any more
(revision 2, 2026-12-10: the previous IB4 lemma compared a hybrid with uniform h and forward-sampled keys to
an "ideal" case that still had the real key and real extractions; the review of commit 5f186ac found this).

### 3.1 Definitions used by the bound
- KeyGen outputs (h, B) with h = g/f, f and g both invertible, so h is a unit of R_q. q = 8380417 has
  2N = 2048 dividing q - 1, so R_q is a product of 1,024 copies of F_q and a uniform element is a non-unit
  with probability delta_unit = 1 - (1 - 1/q)^1024 = 2^-13.0.
- Extract_B(t; rho): the extraction algorithm, with the fixed basis B, target t and fresh randomness rho
  for every call. It keeps no state between calls (the tree is a deterministic function of B).
- Fixed-basis sampler distance. For one (h, B):
      Delta(h, B) = statistical distance between (t, Extract_B(t; rho).s2) with t uniform, rho fresh,
                    and (s1 + s2 h, s2) with (s1, s2) <- D_{Z^2N, sigma}.
  eps_samp = E_{(h,B) <- KeyGen}[Delta(h, B)]. The basis is fixed inside the distance and only the outer
  average is over key generation, so correlations between identities through B are accounted for: given
  (h, B) the N_slots - 4 revealed pairs are independent in both distributions, a hybrid gives
  (N_slots - 4) Delta(h, B) for the joint distance, and the average over KeyGen gives (N_slots - 4) eps_samp.
- dNTRU^x: distinguish KeyGen's h from a uniform UNIT of R_q. (Against uniform R_q, unit membership alone
  would give advantage 2^-13.) KeyGen's key law is the specified generator of 3.9(f): X | S(X) for X a fresh
  output of `extract_bench.keygen` and S(X) the event that `extract_e1.setup` returns; h = g f^-1.
- RLWE: five samples (a_k, r a_k + e_k), k = 0..4, a_k uniform in R_q, r and e_k <- chi, against (a_k, U_k)
  with U_k uniform. RLWE^x is the same with a_0 conditioned on being a unit. For any D there is D' (run D if
  a_0 is a unit, else output 0) with Adv_RLWE(D') = (1 - delta_unit) Adv_RLWE^x(D), so
  Adv_RLWE^x(D) = Adv_RLWE(D') / (1 - delta_unit) <= 1.000123 Adv_RLWE(D').
- Body(m; b_0..b_4) = (Compress(b_0, du), Compress(trunc(b_j) + Encode(m), dv) for j = 1..4): the exact
  encoding applied to five ring elements. For uniform b_k its distribution does not depend on m, because
  trunc(b_j) + Encode(m) is uniform. It is not a uniform bit string and is never treated as one.

### 3.2 Burn-pool theorem for IB-BP (conditional)
Game: section 3 of BURN_POOL.md with user keys s2_i in place of seeds. Corr returns the surviving s2_i, only
after C* has been punctured. Dec(C*) returns accept/reject and the matching slot index, not K. Erasure is
atomic and durable. Adv_IB-BP = |Pr[A = 1 | K real] - Pr[A = 1 | K random]|.
Conventions the proof uses and section 2 leaves implicit (stated here after the reading of tag
`ibe-burn-review-r4`, see the end of this section): Hc output and tag are 256 bits; Hs returns a uniform ordered
tuple of four distinct slots, independently per input; H(h) is one fixed string in this one-key game; Compress
is the rounding map of `extract_bench.comp`, whose bins are cyclic intervals; e2_j <- chi^(256 rep); Dec on
C != C* returns K or reject (returning the slot index as well changes nothing below); Corr is allowed as soon as
all four S* slots are erased (this includes the literal reading "after Punc(C*) or Dec(C*)"); q_D counts
Dec(C*).

G1. Abort if two distinct Hc inputs collide, if two G queries with DISTINCT inputs and equal dc give equal tags (a repeated query returns the same tag
and is not a collision; the challenger's own G(m*, dc*) counts as a query: the "+ 1"), or if a Dec query
C != C* is accepted at a slot whose decoded pair (m_j, dc) the adversary had not queried to G when the Dec
call is made ("never queried" until 2026-12-13; the rule-based oracle below reads the list at that time), or if Dec(C*) is
accepted at a slot whose decoded message m_j != m* has (m_j, dc*) not queried by the adversary when that Dec
call is made ("never queried" until 2026-12-13, as for the third event; this last
clause was missing at tag `ibe-burn-review-r4`; the "Uses" paragraph needs it; G(m_j, dc*) is then unsampled,
2^-256 per slot, at most 4 slots, paid by 4 q_D / 2^256 because q_D counts Dec(C*)). For the third
event: if dc != dc*, G(m_j, dc) is unsampled, probability 2^-256 per slot (it cannot have been sampled inside an
earlier Dec with the same dc: without an Hc collision that query had the same u, so it erased these slots and
the present test would not run). A Dec query made before the challenge exists is in this case too: the
challenger's entry does not exist yet, so every slot test whose decoded pair the adversary has not queried is
against an unsampled point, including for a query that later turns out to share the challenge body. In every
case of the third and fourth events the 2^-256 is paid once per distinct unqueried pair (m_j, dc) of one Dec
call: if two slots of the same call decode to the same unqueried m_j, the second test compares against the
value the first test sampled and compared with the same tag, which did not match (the call would have stopped),
so it cannot match now. A call tests at most four distinct pairs, hence 4 q_D / 2^256. (The distinct-inputs
wording and this paragraph were added 2026-12-13 after Astra 6.3's reading of commit 8996803; no term changes.)
"G queries" in the tag-collision event are the adversary's q_G queries and the challenger's one, not
evaluations inside Dec. A queried point may already have been evaluated inside one Dec call and compared with
that call's tag T without matching (one call at most: a later Dec with the same dc finds the slots erased);
its tag is then uniform on the 2^256 - 1 values other than T, so two distinct points collide with probability
at most 1 / (2^256 - 1), and C(n, 2) / (2^256 - 1) <= n^2 / 2^257 for n = q_G + 1 <= 2^256: the displayed term
stands. (Gap found by the reader of tag `ibe-burn-review-r5`.) If dc = dc*, then (no Hc collision)
the body equals the challenge body and tag != tag*; the only non-adversary entry under dc* is the challenger's
(m*, dc*) with tag*, which therefore cannot match. So after G1 every Dec query other than C* has at most one
claimed message m_g, from the adversary's own list, and Dec(C*) is the one query whose reference entry is the
challenger's. Pr[abort] <= ((q_c + q_D + 1)^2 + (q_G + 1)^2) / 2^257 + 4 q_D / 2^256.
From here on the Dec oracle is the rule "a slot matches iff it decodes to the reference message (m_g from the
adversary's list, or m* for C*); no reference message, no match". It is identical to the real oracle until a
G1 abort, and unlike the abort events it can be evaluated without looking for forgeries on slots whose keys the
simulator will not have. G2, G2s, G3 and E1 to E3 are statements about this rule-based game.

G2. Draw S* at KeyGen, uniform over ordered tuples of four distinct slots and independent of (h, B), all
keys, all oracle tables and the adversary's coins (the law of a fresh Hs value), and program Hs(u*, H(h)) = S*. Abort if (u*, H(h)) was queried to Hs or addressed by Dec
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

Until Q the cases "K real" and "K random" are identical, so Adv in G2 <= Pr[Q in G2]. Reason (reworded after
the reading of tag `ibe-burn-review-r4`; the earlier sentence said tag* "is compared only inside Dec(C*)" and is
"independent of the rest of the view", which is false as worded since tag* is part of C*): before Q the point
G(m*, dc*) is unqueried by the adversary; it is not sampled inside a pre-challenge Dec (that needs the
challenge body before the challenge, excluded by the G2 abort); no oracle answer depends on its K part (Dec(C*)
returns no key, a body-equal query with another tag never matches it, any other query has dc != dc*); and its
tag part enters answers only through comparisons whose outcomes are the bits or are certain.

Order of the next two steps (changed 2026-12-13 on Ng's decision, after the reader of tag `ibe-burn-review-r4`
proposed it and Astra 6.3 derived it independently; before that the bits were guessed first and the sampler
hop was made inside each of the 16 guessed games, which is valid and weaker). Write n = N_slots - 4.

G2s (sampler hop, before any guessing). As G2, except that for every slot i NOT in S* the pair is forward
sampled: (s1_i, s2_i) <- D_{Z^2N, sigma}, Hid(i) := s1_i + s2_i h. The four S* slots are exactly as in G2:
Hid(S*_j) uniform, s2 = Extract_B(Hid(S*_j); fresh rho). G2s is run by a challenger who holds B; it is not a
reduction and need not be efficient. Product-law argument. In G2 and in G2s the whole run is one fixed
(randomised) function of: (h, B); S*; the N_slots pairs (Hid(i), s2_i); and further randomness (among others
m*, r, e1, e2_j, the uniform K of the "K random" case, the Hs, Hc and G tables, Hid at inputs that are not
slots, the adversary's coins) that is independent of the pairs and has the same law in
both games. B enters only through the pairs (it is erased at KeyGen). Conditional on (h, B, S*), in both games
the N_slots pairs are independent of one another (where a pair is extracted, Hid is uniform and independent
on distinct slots and Extract keeps no state and takes fresh coins per call; forward samples are independent); the four S* pairs have the
same law in both games; each of the n other pairs has the real one-identity law in G2 and the forward
one-identity law in G2s. So, conditional on (h, B, S*), the two joint laws of all game inputs are product
laws that differ in exactly n factors, and Q is an event of those inputs. The transfer is applied to the
unconditional probability of the event Q, over all randomness of the game; it is not applied conditional on
any transcript, answer or bit.
  SD:    |Pr[Q in G2] - Pr[Q in G2s]| <= E_{(h,B)}[n Delta(h, B)] = n eps_samp   (S* is independent of (h, B)
         and Delta does not depend on S*).
  Renyi: for each (h, B, S*), Pr[Q in G2 | h, B, S*] <= ( rho_a^n Pr[Q in G2s | h, B, S*] )^((a-1)/a), because
         R_a multiplies over independent factors, equals 1 on the four identical factors and is at most
         rho_a on each of the others (rho_a as defined under "Renyi form" below; probability preservation,
         Prest 2017). Averaging over (h, B, S*), which has the same law in both games, and using concavity
         of x^((a-1)/a): Pr[Q in G2] <= ( rho_a^n Pr[Q in G2s] )^((a-1)/a).

G3[beta], beta in {0,1}^4, defined on G2s: the k-th use is answered with beta_k. For fixed randomness
G3[beta0] = G2s for the true (zero-padded) bits beta0, so Pr[Q in G2s] <= sum over the 16 beta of
Pr[Q in G3[beta]] = 16 Pr[Q in G3[beta]] with beta uniform. (The "Uses" and "until Q" paragraphs above use only
the game rules and erasure, not the law of the keys, so they hold in G2s as in G2.)

Bound on Pr[Q in G3[beta]]. In all games below the simulator draws m* itself, uses no S* key
(uses are answered from beta), sets tag*, K* uniform (identical to G3[beta] until Q), and the output is 1 iff Q.
E1 = G3[beta]: real h; for i not in S*, (s1_i, s2_i) <- D_{Z^2N, sigma} and Hid(i) = s1_i + s2_i h; Hid(S*_j)
     uniform; body = Body(m*; r h + e1, r Hid(S*_j) + e2_j). The S* keys are never read once the uses are
     answered from beta, so they need not be computed: nothing in E1 uses B. (There is no game E0 any more;
     the sampler hop is G2 -> G2s.)
E2: h a uniform unit. E1 uses no trapdoor, so D1 runs it on its input:
     |Pr[Q in E1] - Pr[Q in E2]| <= Adv_dNTRU^x(D1).
E3: D2 gets an RLWE^x instance, sets h = a_0 (a uniform unit, as in E2), Hid(S*_j) = a_j, builds the revealed
     keys from a_0 as in E1, and uses Body(m*; b_0..b_4). Ring-LWE samples give E2 exactly. Uniform b_k give
     E3, so |Pr[Q in E2] - Pr[Q in E3]| <= Adv_RLWE^x(D2) = Adv_RLWE(D2') / (1 - delta_unit).
In E3 the setup (uniform unit h, forward-sampled keys) and the body are independent of m*, and until Q so
is every oracle answer, hence Pr[Q in E3] <= q_G / 2^256. The setup of E3 is not the real one, and it does
not need to be: only this probability is used. Summing, for beta uniform (D1 and D2 draw it themselves),

    Pr[Q in G3[beta]] <= L := Adv_dNTRU^x(D1) + Adv_RLWE(D2') / (1 - delta_unit) + q_G / 2^256,

and therefore Pr[Q in G2s] <= 16 L, Pr[Q in G2] <= n eps_samp + 16 L, and Pr[Q in G2] <= (rho_a^n 16 L)^((a-1)/a).

The reductions, written out (the text at tag `ibe-burn-review-r4` gave one sentence each). Common simulator
Sim(h, a_1..a_4, body mode): (1) draw S* as in G2, beta uniform in {0,1}^4, m* uniform, tag* and K uniform; (2) Hid(S*_j) := a_j; for
every other slot draw (s1_i, s2_i) <- D_{Z^2N, sigma}, set Hid(i) := s1_i + s2_i h, keep s2_i; all slots alive;
(3) Hs, Hc, G lazy tables; if the adversary queries G(m*, x) for any x, output 1 and halt; (4) Dec(C): compute
the slot set and dc; the reference is "challenge" if C = C*, else the unique m in the adversary's G list whose
tag part under dc equals the tag (none: no match; two: halt with 0); for each alive addressed slot in order, a
slot outside S* matches iff Decode(v_j - trunc(u s2)) equals the reference, a slot in S* matches iff the next
unused bit of beta is 1; stop at the first match; mark all four slots dead; return accept and index for C*,
else the K part of the adversary's entry, or reject; (5) Punc marks the four slots dead; (6) Challenge: build
the body by the body mode, halt with 0 if Hs(u*, H(h)) is already defined, else set it to S*; return
((u*, v*, tag*), K); (7) Corr: refused unless the challenge exists and all four S* slots are dead, then return
s2_i for all alive i (none of them is in S*); (8) output 0 when the adversary halts. D1(h'): a_j uniform, body
Body(m*; r h' + e1, r a_j + e2_j) with fresh r, e1, e2_j: E1 on KeyGen's h, E2 on a uniform unit. D2((a_k, b_k)):
h := a_0, body Body(m*; b_0..b_4); D2' returns 0 if a_0 is not a unit and runs D2 otherwise. Neither uses B or
an S* key; D2 never needs r; Compress is applied by D2 to raw samples, so no assumption on compressed samples
is made. Cost: the adversary's time, N_slots - 4 forward samples and ring products, at most 4 q_D slot
decryptions.

Each abort changes each case's output probability by at most Pr[abort], so the statistical terms carry a
factor 2 under the stated convention. Result, with beta drawn uniformly by one explicit pair D1, D2' (the sum
over the 16 beta is 16 times the probability with beta uniform. The earlier text took "the beta that
maximises", which is valid but not constructive):

    Adv_IB-BP <= (N_slots - 4) eps_samp
                 + 16 * [ Adv_dNTRU^x(D1) + (1 - 1/q)^-1024 Adv_RLWE(D2') + q_G / 2^256 ]
                 + 2 (q_s + q_D + q_P) eps_u
                 + ( (q_c + q_D + 1)^2 + (q_G + 1)^2 ) / 2^256
                 + 8 q_D / 2^256                                                                  (SD form)

The unit-conditioning multiplier is the exact (1 - 1/q)^-1024 = 1.000122197...; the rounded 2^-13.0 for
delta_unit is not substituted into it. At N_slots = 131,072 the sampler multiplier is 131,068 (below 2^17; it was 16 * 131,068 = 2,097,088 with the
earlier ordering), and at 2^64 queries of each
kind the last three lines total 2^-125.7.

Renyi form. Q is an event, not a distinguishing bit, so the sampler hop can use probability preservation
instead of statistical distance. Let rho_a = sup over KeyGen outputs (h, B) of R_a(real one-identity pair ||
forward one-identity pair), R_a as in Prest 2017 (so that it multiplies over independent draws). By the
Renyi line of G2s, Pr[Q in G2] <= ( rho_a^(N_slots - 4) * Pr[Q in G2s] )^((a-1)/a) for any a > 1, and

    Adv_IB-BP <= [ 16 * rho_a^(N_slots - 4) * ( Adv_dNTRU^x(D1) + (1 - 1/q)^-1024 Adv_RLWE(D2') + q_G / 2^256 ) ]^((a-1)/a)
                 + the same last three lines                                                   (Renyi form)

The 16 is now inside the exponent: 16^(512/513) = 15.91376 at a = 513, a gain of 0.0078 bits over the earlier
display 16 * [ rho_a^n ( ... ) ]^((a-1)/a). The two forms differ only in the sampler hop. Which one a concrete claim can use is decided in 3.3.

Reading of tag `ibe-burn-review-r4` (94aca1d) by a fresh AI reader in a separate session (brief
`REVIEW_BRIEF_IBE_R4.md`, report `REVIEW_IBE_R6_outer_theorem_fresh_reader.md`; not a human review). The reader
wrote the game, tried attacks and stated its own theorem before reading from "G1." onwards; it discloses that
the brief itself named G1 to G3, the factor 16, eps_u and E0 to E3, so its route was derived with those hints.
Verdict: both displayed forms hold for every classical-ROM adversary given the sampler premise and the two
symbolic assumptions, after corrections to the proof text; no displayed number changes; no attack found inside
the game; correctness is not used anywhere. I checked each finding against the text above and applied it:
- Two errors in the text: G1 did not cover Dec(C*) accepting at a slot that decodes to an unqueried m' != m*
  (added to G1; at most 4 * 2^-256, inside the existing 4 q_D / 2^256); and the "until Q" sentence was false as
  worded (reworded; the inequality stands).
- Six gaps, all filled above: the rule-based Dec oracle after G1; D1 and D2 as algorithms; uniform beta in
  place of the maximising beta; pre-challenge Dec queries in G1; the law and independence of S*; the earlier
  internal sampling of G(m_j, dc).
- Confirmed by its own derivation: eps_u holds for every h and r and for adaptively chosen targets; one use
  per S* key; the pointwise argument for the factor 16 with adaptive bits and fewer than four uses; the
  ring-LWE embedding with truncation and compression; the unit factor; the Renyi step including the average
  over keys and the position of the exponent; no missing term for Hid queries, H(h), non-unit h or tag length.
  I confirmed in `extract_bench.keygen` that g as well as f is tested for invertibility.
- A sharpening the reader proposed, ADOPTED on 2026-12-13 (game G2s above; at commit 8996803 it was recorded
  here as checked and not adopted): do the sampler hop on
  G2 (which still holds the four S* keys from Extract_B; given (h, B) the two joint laws still differ only in
  the N_slots - 4 other pairs) and guess the bits afterwards. Then the SD form reads (N_slots - 4) eps_samp +
  16 (Adv_dNTRU^x + ... + q_G / 2^256) (multiplier 2^17.0 instead of 2^21.0 on eps_samp) and the Renyi form has
  16^((a-1)/a) in place of 16. The forms displayed at r4 are valid and weaker; for a = 513 the gain in the Renyi form
  is 0.008 bits.
- What the theorem does not give, in the reader's words and accepted: any string of the right length burns
  four slots, so one injected string with the same u makes the receiver reject an honest ciphertext, and
  N_slots / 4 = 32,768 chosen strings erase the pool (availability is outside the theorem); the adversary does
  obtain up to four chosen one-bit predicates on the S* keys; forward secrecy here means K* stays pseudorandom
  against a later copy of every surviving key, and requires erasure that is atomic with respect to releasing
  the Dec answer, durable, and not undone by backups, replicas or rollback; one challenge, one receiver (Hid
  does not take h as input), classical random oracles only.
- Outside this claim, noted by the reader and not changed here: in `../BURN_POOL.md` the display of section 4
  has no factor 2 on the abort terms and the body of section 5 still says a use needs a claimed message,
  although the correction paragraph at the top of section 5 overrides both.
- Not checked by this reader: 3.3 to 3.11, the hardness assumptions, any code.

Focused check of tag `ibe-burn-review-r5` (5fd07ff) by another fresh AI reader (brief `REVIEW_BRIEF_IBE_R5.md`,
report `REVIEW_IBE_R7_ordering_G1_fresh_reader.md`; not a human review). It derived both orders of the sampler
hop and the guessing before reading G2s, with the hints it discloses (the brief gave L, the two steps and their
costs), and obtained n eps_samp + 16 L and (16 rho_a^n L)^((a-1)/a) for sampler-first, the r4 forms for
guess-first. Verdicts: G2s and the product-law argument hold sentence by sentence, including the direction
of the divergence and the averaging over (h, B, S*); G3[beta] on G2s holds; both displays follow; 131,068,
16^(512/513) = 15.91376 and 2^-123.75644 reproduced; every updated figure in 3.3, 3.5 and 3.11 is right and
every earlier one correctly labelled; nothing that held at r4 is weakened. It did not re-derive E2, E3, the
unit factor or L. One gap and six presentation defects, all confirmed by me and corrected after the tag: the
tag-collision count assumed fresh uniform tags although a point may have been tested inside one Dec call
(closed in G1: 1 / (2^256 - 1) per pair, term unchanged); the list of further randomness and the parenthesis
on Hid in G2s; "E0 to E3" in 4c; "the displayed forms are valid and weaker" above; the status paragraph; and
"never queried" in G1's third event, which must be "not queried when the Dec call is made".

### 3.3 Which sampler theorem covers the extraction
Texts read: Prest 2017 (Renyi divergence), Falcon specification 1.2, Howe-Prest-Ricosset-Rossi 2020,
Ducas-Prest 2016. The ePrint pages for GPV and DLP were not reachable; GPV is used through Prest's citation.

Theorem that applies in exact arithmetic. Prest 2017, Lemma 6 (proof via GPV and Micciancio-Regev Lemma
4.4): if every per-coordinate width sigma_j = sigma / ||b~_j|| is at least eta_eps(Z^n), Klein's sampler
with exact real arithmetic and exact integer Gaussians outputs each lattice point with probability within a
factor ((1 + eps/n) / (1 - eps/n))^n, about 1 +- 2 eps, of the ideal D_{Lambda + c, sigma}. Forward sampling
against "uniform t then ideal preimage" adds a factor between (1 - eps)/(1 + eps) and its inverse, since
sigma >= eta_eps of the lattice {(x, y): x + y h = 0}, which B generates. So in exact arithmetic the pair
ratio is within about 1 +- 4 eps for every fixed (h, B) with ||B||_GS <= 1.17 sqrt(q), which KeyGen enforces:

| | sigma of `params.py` | Falcon-1024 ratio |
|---|---|---|
| eps (from sigma = eta_eps(Z^2N) * 1.17 sqrt(q)) | 2^-64 | 2^-36 |
| Delta(h, B) <= 2 eps; SD form sampler term 131,068 * Delta (2,097,088 * Delta, giving 2^-42 and 2^-14, before the reordering of 3.2) | 2^-46 | 2^-18 (useless) |
| rho_513 <= 1 + 513 (4 eps)^2 / 2; rho_513^131068 | 1 + 2^-99 | 1 + 2^-43 |

So if the exact-arithmetic theorem applied to the code, either width would do in the Renyi form, and the
narrower one gives 228 MiB instead of 234 MiB and less decryption noise.

Where the implementation departs from the theorem's hypotheses, in order of how much is missing:
1. Floating point. The code computes the tree, the targets and every centre in 53-bit doubles. Prest's
   Lemma 8 bounds the ratio to the exact sampler by e^(+-C), C growing like n times the errors of the
   centres and widths. The Falcon specification (2.5.2) reports those errors as at most 2^-40 by experiment
   at q = 12289 and gets a worst-case log-ratio of 20 n * 2^-40. That is a relative error near 2^-26 per
   extraction, far too large for the SD form (times 2^17; 2^21 before the reordering of 3.2) at ANY sigma, and harmless in the Renyi form
   (1 + 513 * 2^-52 / 2 per identity). Here q is 682 times larger. I measured only the top-level target
   t = point * (G, -F) / q against exact integers on the benchmark key (`extract/precision_check.py`,
   16,384 coefficients): absolute error at most 2^-34.1, mean 2^-37.2, so already 2^6 above Falcon's
   figure. Errors of the centres inside the recursion and of the leaf widths were not measured (that needs
   a high-precision run of the tree). Taking 2^-34 at face value in the specification's formula gives a
   relative error about 2^-20 and rho_513^131068 about 1 + 2^-14, still fine in the Renyi form, but the
   constants 154 and 1.312 in that formula were derived for Falcon's parameters and I did not re-derive them.
2. Integer sampler. Howe et al. Theorem 6 covers SamplerZ for widths in [sigma_min, sigma_max] with a base
   table satisfying R_513 <= 1 + 1/(4 Q_bs) and an exponential approximation of stated accuracy, for Falcon's
   table at sigma_max = 1.8205. At the Falcon ratio the benchmark key's leaf widths are 1.315 to 1.755, inside
   [1.298, 1.8205], with Falcon's own table: hypotheses met as far as I can check, for 2^28 leaf samples
   against their 2^64 budget. At the `params.py` width the leaves are 1.655 to 2.208 and I regenerated the
   table for 2.237 myself: outside the published analysis.
3. Fast Fourier sampler versus Klein. Ducas-Prest prove that the fast Fourier nearest plane algorithm is the
   nearest plane algorithm for a re-indexed basis; the Falcon specification applies Klein's analysis to the
   randomised version on that basis. I did not find the randomised statement proved in the texts I could
   open. The width hypothesis was checked for the tree's own ordering on the benchmark key (1,024 leaf
   widths, smallest 1.655 against eta = 1.634 at the design width; 1.315 against 1.298 at the Falcon ratio),
   but KeyGen only tests the two-row bound ||B||_GS <= 1.17 sqrt(q), not every leaf.
4. Key generator. The prototype rounds continuous Gaussians for f and g. This changes which distribution
   dNTRU^x is assumed for, not the sampler bound.

Conclusion (narrowed 2026-12-10 after review of commit b0a289e).
- SD form. No available estimate certifies it. The exact-arithmetic term at the Falcon ratio is already
  2^-18, and at the `params.py` width the only floating-point estimate available (the Falcon formula) is an
  UPPER estimate of a log-ratio, about 2^-20 to 2^-26, which is far above what the multiplier 2^17 tolerates (2^-14 and 2^21 before the reordering of 3.2).
  That is a failure to certify, not a lower bound: nothing here shows the actual statistical distance of any
  double-precision sampler is large, and the measured quantities are errors of centres on tested runs, not a
  distance between distributions of extracted pairs.
- Renyi form. Pr[Q in G2] <= ( R * Pr[Q in G2s] )^(512/513) (written with E0 and E1 before the reordering of 3.2) holds for any valid bound R on
  R_513(actual || forward) for the whole pool. What R has to be made of is in 3.4. The exponent alone turns an
  INNER probability of 2^-128 into 2^-127.75; with the factor 16 inside the exponent the contribution is
  (16 * 2^-128)^(512/513) = 2^-123.758, written 2^-123.75 throughout (it was 16 * 2^-127.75 = 2^-123.750 with
  the earlier ordering; both truncate to the same two decimals), before
  the abort terms are added, and with dNTRU^x and five-sample ring-LWE still symbolic (section 4 only models
  them). "0.25 bits" is the cost of the exponent on the inner bracket, not the loss of the theorem.

### 3.4 Binary64 sampler against a 200-bit reference at the Falcon-ratio width (added 2026-12-10; no reader yet)
Scripts and raw output: `extract/ref_compare.py`, `extract/refcmp/`, `extract/renyi_budget.py`. This is evidence
about tested executions. It is not a bound.

Method. Six master keys from the prototype generator, seeds 101 to 106 (accepted after 23, 2, 11, 14, 3, 13
attempts), 1,000 identities each. For every extraction the pinned binary64 code (ffsampling_fft and samplerz
of falcon.py 5145a81, unmodified; only the call into samplerz is wrapped) records the centre and width passed
to each of its 2,048 samplerz calls and the integer returned. The reference recomputes the FFT roots, the
basis FFT, the Gram matrix, the LDL tree and the target point * (G, -F) / q at 200 bits from the exact integer
basis and target, and runs the same recursion with the recorded integers replayed, so each reference centre
is conditioned on the same earlier choices. sigma is the binary64 constant taken exactly. The worst trace
(seed 105, identity 695) was re-evaluated at 400 bits: every reported figure agrees to all printed digits.

Largest observed values (12,288,000 samplerz calls, 6,000 extractions):

| Quantity | Largest observed | Per key (seeds 101..106) |
|---|---|---|
| Centre error, absolute (delta_c) | 2^-33.17 | 2^-33.62, -33.71, -33.46, -33.62, -33.17, -34.02; means 2^-36.4 to 2^-37.4 |
| Width error, relative (delta_sigma) | 2^-43.67 | 2^-44.73, -45.05, -44.42, -44.29, -43.67, -44.84 |
| Smallest leaf width minus sigma_min = 1.29828 | 0.00248 (no leaf out of range) | 0.00323, 0.0114, 0.00248, 0.00955, 0.00973, 0.0195 |
| sigma_max = 1.8205 minus largest leaf width | 0.0467 | 0.0477, 0.0588, 0.0467, 0.0563, 0.0565, 0.0696 |
| Error of z B before the final rounding (values up to 2^23) | 2^-21.81 | distance to a rounding boundary at least 0.49999973 |
| Rounded preimage equals rounded 200-bit z B; s1 + s2 h = Hid(i) (first run, `refcmp/`) | 6,000 of 6,000 | |
| Rounded preimage equals z B computed in exact integers (second run, `refcmp2/`, same keys, fresh sampler randomness) | 6,000 of 6,000 | |

The second run (`refcmp2/`, 2026-12-11) repeats everything with new sampler randomness and replaces the rounded
reference by z B in exact integers (the leaf integers are the coefficients of z in a fixed permutation). Its maxima:
centre error 2^-33.11, relative width error 2^-43.67 (a property of the tree, unchanged), error before rounding
2^-21.77, same leaf margins. Over both runs: 24,576,000 calls, largest centre error 2^-33.11.

At the call with the largest absolute centre error (seed 105, identity 695) the centre is -6635.96, so that
error is a relative error of about 2^-45.86. The largest centre magnitude in the same trace, about 44,608, is at
a different call. The centre error exceeds Falcon's reported 2^-40 in absolute terms because the centres here
are thousands of times larger than at q = 12289, not because the relative precision is worse.

Bounds a theorem needs, and how each enters R_513(actual || forward) for one extraction. Write the actual
sampler as 2,048 sequential calls z_k <- SamplerZ(c64_k(z_<k), s64_k), and the exact-arithmetic sampler as
z_k <- D_{Z, c_k(z_<k), s_k}. The extracted pair is an injective function of (t, z) when the final rounding is
right. R_a is multiplicative along the sequence with a supremum over the histories z_<k in the support of the
actual sampler (the base sampler has support {0..18}, so that support is bounded at every call).

| # | Required bound (uniform over generated bases and over histories in the actual support) | Entry into ln R_513, one call | One extraction (2,048 calls) | Observed, if it were a bound |
|---|---|---|---|---|
| a | s_min <= s_k, s64_k <= s_max = 1.8205 | hypothesis of (b) and of Prest Lemma 6 (s_k >= eta) | hypothesis | margin 0.0025 below, 0.047 above |
| b | SamplerZ(c, s) against D_{Z,c,s} for binary64 inputs in range | Howe et al. Theorem 6, Cond. (2): table R_513 <= 1 + 1/(4 Q_bs), Q_bs = 2^76, plus the exponential's Cond. (1) | order 2^-65 (about 2 iterations per call; my reading of their proof, constants not re-derived) | not measured (published) |
| c | \|c64_k - c_k\| <= delta_c | 513 delta_c^2 / (2 s^2), at most 152.2 delta_c^2 | 2^18.25 delta_c^2 | 2^-48.1 |
| d | \|s64_k / s_k - 1\| <= delta_sigma | 513 delta_sigma^2 | 2^20.0 delta_sigma^2 | 2^-67.3 |
| e | final rounding error below 1/2 | none if it holds; otherwise the output is not the pair of z | exceptional event | 2^-21.8 against 0.5 |
| f | exact-arithmetic recursion = Klein's sampler for a re-indexed basis | R_infinity factor of Prest Lemma 6, 1 + 2 eps | with forward sampling 1 + 4 eps = 1 + 2^-34 | not tested |

Rows c and d: the per-call forms are the continuous-Gaussian values a d^2 / (2 s^2) and a delta^2; I checked
them against the discrete Gaussians directly (`extract/renyi_budget.py`, s in {1.29828, 1.5, 1.8205}, 16 centres,
errors 2^-22 to 2^-40, agreement to 3 decimal places of the exponent). That is a numerical check on a grid; a
proof would get the same form from the smoothing bound on the two normalisers. The actual and reference
calls are joined by R_a(P || R) <= R_a(P || Q) * R_infinity(Q || R) only where R_infinity is finite, which is
why the support has to be the bounded actual one.

Budget. For the pool (131,068 extractions, 2^28.0 calls) to cost at most ln R = 2^-8, a factor 1.0039 on the
bracket:
- sequential form (rows c, d summed over calls): delta_c <= 2^-22.2 and delta_sigma <= 2^-23. Observed
  maxima are 11.0 and 20.7 bits inside. With the observed maxima used as if they were bounds, the pool costs
  ln R = 2^-31.1 from c and d.
- Falcon specification form (2.7), log-ratio at most 20 n (delta_c + delta_sigma) per extraction, then
  R_513 <= 1 + 513 delta^2 / 2: delta_c + delta_sigma <= 2^-30.8. Observed 2^-33.17 is 2.3 bits inside; used as
  a bound it gives ln R = 2^-12.7 for the pool. This form adds errors linearly, the sequential form adds
  their squares, hence the difference. Its constants were derived for Falcon's parameters and I did not
  re-derive them.
So the tested executions stay within either budget, with no leaf out of range and no rounding near a boundary.

First step that still needs something, in the order the proof uses them:
1. Row a needs a proof for every accepted basis that all 1,024 tree leaves satisfy q/1.17^2 <= ||b~||^2 <=
   1.17^2 q. KeyGen tests two norms. Howe et al. state both inequalities for Falcon (their (18), (19)); I
   did not find or check a proof that the two tested norms dominate the leaves in the tree's ordering. The
   smallest observed margin (0.0025 on a width of 1.3) leaves no room for doubt to be absorbed numerically:
   the width error is far smaller, but an accepted basis that violated the claim by 0.2% would leave the range.
2. Rows c and d need a UNIFORM NUMERICAL BOUND: an a-priori rounding-error analysis of the pinned FFT, tree
   and recursion at q = 8380417, valid for every accepted basis and every history in the actual support.
   This is the first step with no published support at all. The Falcon specification's own figure is
   experimental too (two precisions compared), so nothing can be imported. The observed 2^-33.17 is a
   maximum over 1.2 * 10^7 calls on six keys; the pool makes 2^28 calls on one key, and the theorem
   quantifies over all keys. The slack against the sequential budget (11 bits) is what such an analysis
   would have to fit in.
3. Row e needs the same kind of analysis for the last FFT (a bound below 1/2 on values up to about 2^23;
   observed 2^-21.8), or an explicit exceptional-event term.
4. Row f needs a proof that the randomised fast Fourier recursion in exact arithmetic is Klein's sampler on
   the re-indexed basis whose Gram-Schmidt norms are the leaves. Ducas-Prest prove the deterministic
   version; the Falcon specification asserts the randomised one.
5. Row b is published, but its hypotheses name the table and the exponential approximation only. The
   exponent passed to it is computed in binary64 inside SamplerZ; I did not check whether the proof covers
   that rounding.
No exceptional-event allowance is needed for tails if the supremum is taken over the actual (bounded) support,
as above; one is needed only if step 3 cannot be proved outright.

Decision. Nothing observed argues against the 228 MiB Falcon-ratio design: no out-of-range leaf, errors
inside both budgets. The claim R_513^pool <= e^(2^-8) (1 + 2^-34)^131068 = 1.0039 * 1.0000076 is what a rigorous
error analysis of the pinned implementation (steps 1 to 3) plus step 4 would deliver; today it is unproved.

### 3.5 Leaf range, one per-call Renyi bound, and the precision the proof needs (added 2026-12-11; no reader yet)
Scripts and output: `extract/leaf_lemma_check.py`, `samplerz_exact.py`, `clamp_check.py`, `trace_exact.py`,
`joint_budget.py` and their `.json` files. This section supersedes the per-call budget table of 3.4 (which
multiplied separate order-513 divergences) and item 1 of its list. Computed statements are for the inputs
listed, not for all inputs.

**(a) Leaf lemma (Ng's arithmetic-harmonic argument), checked against the pinned code.**
- Root. B = [[g, -f], [G, -F]], Gram = B B*. ldl_fft gives D00 = G00 = w_j = |f(z_j)|^2 + |g(z_j)|^2 and
  D11 = det/D00 = q^2 / w_j, since fG - gF = q.
- Node. For a real positive array d, pinned split_fft returns d0[i] = (d[2i] + d[2i+1])/2 and
  d1[i] = (d[2i] - d[2i+1]) / (2 w[2i]) with |w[2i]| = 1. ffldl_fft forms [[d0, d1], [adj d1, d0]], whose LDL
  pivots are d0 and d0 - |d1|^2/d0 = d[2i] d[2i+1] / d0[i]: the arithmetic and harmonic means of the pairs
  (2i, 2i+1). Both arrays are real and positive again, so the induction runs. At n = 2 the two entries of each
  array are equal and are returned as the leaves.
- Hence each leaf is an iterated AM/HM over a block of its root array and lies in [HM, AM] of that array; the
  all-arithmetic and all-harmonic paths attain AM and HM exactly.
- gs_norm. sqnorm([f, g]) is an exact integer and equals AM(w) (Parseval). q^2 sqnorm([Ft, Gt]) = AM(q^2 / w),
  computed in binary64.
- Exact consequence. If AM(w) <= 1.17^2 q and AM(q^2/w) <= 1.17^2 q, then HM(w) = q^2 / AM(q^2/w) >= q/1.17^2
  and likewise HM(q^2/w) >= q/1.17^2, so every exact squared leaf lies in [q/1.17^2, 1.17^2 q] and every exact
  width in [sigmin, 1.77722]. I agree with the lemma.
- Numerical check at 200 bits on the six keys: root pivots equal w and q^2/w to 2^-184; every node's child
  pivots equal the pairwise AM and HM to 2^-194; pivots real; min leaf / HM = max leaf / AM = 1 for both root
  arrays; 512 leaves under each.

Two qualifications, both at the lower boundary:
1. The implemented test compares a binary64 value of AM(q^2/w) with binary64 1.17^2 q. On the six keys the
   binary64 value is within 2^-48.3 (relative) of the exact one; no uniform bound is proved. So the test
   implies the exact inequality only up to that error.
2. The lemma's lower limit is sigmin itself, with zero margin (sigma/(1.17 sqrt q) - sigmin = 6 * 10^-17 in
   binary64), and binary64 leaves differ from exact ones by up to 2^-42.7 relative on the six keys. An accepted
   basis at the boundary could therefore hand samplerz a width below sigmin (ccs > 1), outside its stated
   input condition. Observed margins are 0.0025 to 0.0195, so this did not occur.
   Repair: accept only if gs_norm <= 1.17^2 q (1 - 2^-30), or any margin above the proved rounding error.
   This changes the key distribution negligibly and needs the same uniform rounding bound as (d) below.

**(b) The pinned samplerz is not close to the ideal Gaussian at order 513.** One loop iteration is a function
of 72 table bits, a sign bit and 64 comparison bits, so the output law P of the code is computable exactly for
given binary64 (mu, sigma): P(z) is proportional to RCDT-probability(z0) * ((approxexp(r, ccs) - 1) >> s) / 2^65
(`samplerz_exact.py` calls the pinned approxexp and repeats the code's own floating-point expressions).
berexp sets s = min(s, 63). For outputs whose exponent has s >= 64 the acceptance probability is therefore
2^-64 instead of about 2^-s, too LARGE by up to 2^20.

| Input | Outputs with s >= 64 | Their total mass | Largest P/ideal there | ln R_513(P, ideal) | ln R_6 | ln R_4 |
|---|---|---|---|---|---|---|
| sigma = sigmin, mu integer | 4 | 2^-121.4 | 2^20.0 | 13.7 | 2.3 * 10^-12 | 3.6 * 10^-24 |
| sigma = 1.315, mu integer | 4 | 2^-121.4 | 2^16.1 | 11.0 | 3.2 * 10^-18 | 2.7 * 10^-27 |
| sigma = 1.35, mu integer | 2 | 2^-128.6 | 2^8.4 | 5.6 | 2.5 * 10^-27 | 1.6 * 10^-27 |
| sigma >= 1.4 | 0 | 0 | | 2 * 10^-25 | 2 * 10^-27 | 2 * 10^-27 |
| Worst trace (seed 105, id 695), all 2,048 calls summed | 335 calls affected | 2^-117.8 | 2^16.9 | 1,425 | 1.0 * 10^-16 | |

R_a(P, ideal)^(a-1) = sum P (P/ideal)^(a-1), so a point of mass 2^-121 with ratio 2^20 contributes
2^(20(a-1) - 121): harmless for a <= 6, ruinous for a >= 8. This is the direction the Q-event argument needs
(actual in the first slot). Howe et al. note that s >= 64 "happen very rarely" and saturate "without loss in
precision"; that is true for statistical distance, but their condition (1) is a relative-error condition for
all x, and as I read it the saturated berexp does not meet it for x below -64 ln 2. So their Theorem 6 does
not supply the order-513 bound for this code, and the Renyi form of 3.2 with a = 513 is NOT available for the
pinned sampler. With the saturated outputs removed (reject when s >= 64) the same computation gives
ln R_513 <= 3.2 * 10^-25 per call and P/ideal - 1 <= 1.5 * 10^-12 on every input tried (35 grid inputs, 318
random and boundary inputs, the 2,048 calls of the worst trace).

Three ways through, with the effect on an inner probability of 2^-128 (before the abort terms; the two
computational advantages stay symbolic):

| Route | Change to the code | Sampler cost | Contribution after the factor 16 |
|---|---|---|---|
| A. Order a <= 6 | none | exponent 5/6 | about 2^-103.3 (2^-102.7 with the ordering of 3.2 before 2026-12-13) |
| B. Statistical-distance step to the rejecting variant, then order 513 | none | additive (pool sum of saturated mass), made on Pr[Q in G2] before the guessing: 2^-93.4 if every call were worst, 2^-100.8 at the worst-trace rate (16 times these, 2^-89.4 and 2^-96.8, with the ordering of 3.2 before 2026-12-13) | that additive term dominates |
| C. Reject when s >= 64, order 513 | one branch in berexp (must be made constant-time) | exponent 512/513 | about 2^-123.75 |

Route B is valid because the pinned code and the rejecting variant agree unless a saturated output is
accepted, so the pool's statistical distance is at most the summed mass. Route C is the one that keeps the
target; it changes extraction only, so it is a change to setup, not to encapsulation or decapsulation.

> Correction (2026-12-11): (c) and (d) below are superseded by 3.6. The claim K <= 1.001 is false, the
> quoted ||e_s|| omits the ideal mass outside the proposal outputs, and the thresholds of (d) and items 2, 4
> and 6 of the specification are not certified. They are kept for the record only.

**(c) One per-call bound, no composition through an intermediate.** Fix a history. Let S = D_{Z, mu*, sigma*}
be the ideal law at the exact-arithmetic centre and width, P the code's law at the binary64 inputs it actually
receives, and eps(z) = P(z)/S(z) - 1 for every integer z (so eps = -1 outside the support of P). Then, as an
identity, because sum_z S(z) eps(z) = 0,
  R_a(P, S)^(a-1) = sum_z S(z) (1 + eps(z))^a = 1 + sum_z S(z) [ (1 + eps)^a - 1 - a eps ]
and (1 + e)^a - 1 - a e <= (a(a-1)/2) e^2 max(1, (1+e)^(a-2)), so
  ln R_a(P, S) <= (a/2) K ||eps||^2,  ||eps||^2 = sum_z S(z) eps(z)^2,  K = max(1, (1 + max eps)^(a-2)).
eps is a pointwise product of three ratios minus 1: code law over ideal at the binary64 inputs (e_s), centre
shift (first order (z - mu) dc / sigma^2, norm dc/sigma), width shift (first order ((z - mu)^2/sigma^2 - 1) ds,
norm sqrt(2) ds). Ratios multiply pointwise, so this is a single order-a bound; the triangle inequality in
the S-weighted 2-norm gives
  ln R_a(per call) <= (a/2) K ( dc/sigma* + sqrt(2) ds + ||e_s|| )^2 ,  K <= 1.001 for dc, ds <= 2^-21, a = 513.
What is proved and what is not: the identity and the inequality for (1+e)^a are elementary. The first-order
norms dc/sigma and sqrt(2) ds are the continuous-Gaussian moments; for the discrete Gaussian at sigma >= 1.298
and for the second-order terms I checked the displayed bound numerically, not by proof: `joint_budget.py`
computes the exact ln R_513 of the code's law (rejecting variant) against the ideal at shifted centre and width
for 189 combinations; the largest ratio to the formula with K = 1 is 1.00008, and for mixed errors it is 0.50
(the two perturbations are orthogonal, so the triangle form is conservative by up to 2). ||e_s|| <= 2^-44.7
on the inputs tried. Across calls and extractions the per-call suprema multiply at the same order (Renyi chain
rule over histories), and exact-arithmetic Klein against the forward law enters as a pointwise ratio bound
(R_a(P, S') <= R_a(P, S) sup(S/S')), also at the same order. The Holder fallback is therefore not needed.

**(d) Admissible errors for the whole pool.** Calls: 131,068 * 2,048 = 268,427,264 = 2^28.0. Budget as in 3.4:
ln R_a(pool) <= 2^-8, so 2^-36.0 per call.

| | Route C (a = 513) | Route A (a = 6) | Largest observed (3.4, both runs) |
|---|---|---|---|
| Combined condition dc/sigmin + sqrt(2) ds + 2^-44.7 | <= 2^-22.00 | <= 2^-18.79 | 2^-33.49 |
| Centre error if width error were 0 | 2^-21.63 | 2^-18.42 | 2^-33.11 (both runs) |
| Width error (relative) if centre error were 0 | 2^-22.50 | 2^-19.29 | 2^-43.67 |
| Equal split | dc <= 2^-22.63, ds <= 2^-23.50 | dc <= 2^-19.42, ds <= 2^-20.29 | |
| Pool ln R if the observed maxima were bounds | 4.8 * 10^-10 | smaller | |

**Specification for the binary64 error analysis** (route C; every accepted basis, every history in the support):
1. gs_norm in binary64 within a proved relative error eta of exact, and acceptance threshold lowered by more
   than eta plus the leaf error, so that sigmin < binary64 width < 1.8205 at every leaf.
2. |mu - mu*| <= 2^-22.63 and |sigma/sigma* - 1| <= 2^-23.50 at every call, or any pair meeting the combined
   condition. Against the observed maxima this leaves 10.5 bits for the centre and 20.2 bits for the width.
3. Final inverse FFT error below 1/2 (observed 2^-21.8).
4. ||e_s|| and max e_s bounded over ALL binary64 (mu, sigma) in range, not only the inputs computed here;
   the law is piecewise explicit in r and sigma, so an interval computation should do it.
5. Randomised fast Fourier recursion equals Klein's sampler in exact arithmetic (unchanged from 3.4).
6. The discrete-Gaussian moment bounds behind (c).
The first unsupported inference is now item 4 together with the saturation of (b): until the code rejects at
s >= 64 (or route A or B is taken), no precision of the tree and centres gives an order-513 bound.

### 3.6 SamplerZ revision C and a direct per-call bound (added 2026-12-11; mine, no reader yet)

This section supersedes 3.5(c) and 3.5(d). Two errors in them were found by the reviewer of commit 037b102:
the envelope K <= 1.001 is false under 3.5's own definition (at dc = 2^-23, ds = 2^-24 one archived row has
max eps = 7.7 * 10^-6, so (1 + max eps)^511 = 1.004), and `joint_budget.py` summed ||eps||^2 over the
proposal outputs only, omitting eps = -1 on the ideal mass outside them. The tolerances of 3.5(d) were
therefore not certified. Nothing below uses K or an L^2 norm.

**(a) Revision C, pinned.** `extract/samplerz_c.py`, revision string "C-1". The only change from the pinned
`samplerz.py` (falcon.py 5145a81) is in berexp: with raw_shift = int(x * ILN2) computed as in the pinned code,
  raw_shift >= 64  =>  the current proposal is rejected and the sampling loop continues.
It is implemented as zc_C = ((approxexp(r, ccs) - 1) >> min(raw_shift, 63)) AND mask, mask = all-ones if
raw_shift < 64, else 0; the lazy 8-byte comparison "U < zc" is left untouched, and no U is below 0. Input
condition (binary64): SIGMIN <= sigma < 1.8205, as for the pinned code. This is a change to extraction
(setup) only; encapsulation and decapsulation are unchanged. The original pinned sampler is not altered and
every statement of 3.4 about it stands.

Boundary test (`test_samplerz_c.py`, crafted byte streams so that the 2^-64 events are hit deterministically;
13 fixed widths x 10 centres plus 4,000 random inputs, every proposal (z0, b)):

| Raw shift | Proposals tested | Enumerated law | Pinned code | Revision C |
|---|---|---|---|---|
| <= 62 (1% sample) | 1,494 | accept iff U < zc | as enumerated | as enumerated |
| 63 | 760 | accept iff U < zc, zc = (approxexp - 1) >> 63, 0 or 1 | as enumerated | as enumerated (same as pinned) |
| 64 to 83 | 5,737 | pinned: accept iff U < (approxexp - 1) >> 63; C: never | accepts at U = 0 in 5,572 cases | rejects, reads exactly one further proposal, in all 5,737 |

For each proposal U ranges over 0, 1, 2^64 - 1 and zc - 1, zc, zc + 1. No mismatch with the enumerated law;
on a rejection both codes consume the same number of bytes; on 20,000 random streams the two codes return
the same integer (they differ with probability below 2^-122 per iteration, see (b)).

**(b) Masked decision and the retry path.** What was assessed (`retry_c.py`), and what was not:
- Decision. The mask replaces a data-dependent branch. In a constant-time port it is computed without a
  branch from the shift count (sign bit of raw_shift - 64) and applied before the comparison, so a masked
  proposal executes the same instructions as any rejected proposal. raw_shift must be computed from x
  without a saturating or trapping float-to-int conversion (x < 2^7 here, see (c)).
- Comparison bytes. Each byte is uniform and the loop continues iff it equals the corresponding byte of zc,
  probability exactly 1/256 whatever zc is, zc = 0 included. So the number of bytes read per iteration has
  the same law for every input and every proposal: Pr[at least i + 1 bytes] = 256^-i, mean 1.00392. An
  implementation that reads all 8 bytes unconditionally removes even that.
- Iterations. The number of iterations is geometric with the per-iteration acceptance probability
  p(mu, sigma), exact for given inputs. Over 60,196 grid inputs (201 widths x 298 centres):
  p in [0.58495791749514, 0.58495791749516], max/min - 1 = 2^-45.4, mean 1.7095 iterations; revision C lowers
  p by at most 2^-122.2 relative to pinned, and a proposal is masked with probability at most 2^-58.2. So
  the retry count is not constant, but its law is the same for all inputs up to 2^-45.4 on the grid tried.
  That is the isochrony notion of Howe et al., not a fixed iteration count; the 2^-45.4 is a grid maximum,
  not a bound, and I did not turn it into a leakage statement over 2^28 calls.
- Empirical. 200,000 calls with identical streams: outputs, iteration counts and byte counts identical to the
  pinned code; 1.7089 iterations and 18.80 bytes per call, 11.0039 bytes per iteration, at most 16 iterations.
- Not assessed: wall-clock timing. The prototype is Python and is not constant time anywhere (big-integer
  arithmetic, table loop over Python ints, floats). No C implementation of revision C exists, so no timing
  measurement of the retry path exists either. A fixed-iteration variant (always k proposals, select the
  first accepted with masks) fails with probability 0.415^k, i.e. k = 101 for 2^-128, about 59 times the mean
  work; I did not adopt it.

**(c) Direct bound on ln R_513(P_C, S_exact).** Sampler inputs: binary64 mu' and sigma'. Ideal law
S_exact = D_{Z, mu, sigma} with mu = mu' - c, sigma = sigma'/(1 + t), |c| <= dc, |t| <= ds. Let s = floor(mu'),
r' = mu' - s (CORRECTION 2026-12-11, Ng: not exact; for mu' = -2^-55 the code computes 1.0. See 3.7, which
uses the rounded value on [0, 1]), k = z - s in {-18, ..., 19} the 38 outputs revision C can
produce, m = k - r'. One loop iteration proposes k with probability RCDT-prob(z0(k))/2 and accepts with
probability zc/2^64, so with c0 the binary64 constant INV_2SIGMA2 as a real number,
  P_C(k) is proportional to tau_k alpha_k exp(-m^2 / (2 sigma'^2)),
  tau_k = RCDT-prob(z0) exp(z0^2 c0),   alpha_k = (zc / 2^64) / (ccs_eff exp(-x')),
x' = m^2/(2 sigma'^2) - z0^2 c0 the exact real exponent, ccs_eff = 2 int(ccs 2^63)/2^64 (one constant per
call, so its rounding cancels in the normalisation). Then exactly, with w the restriction of S_exact to the
38 points renormalised and out the ratio of S_exact-mass off those points to the mass on them,
  1 + eps_k = P_C(k)/S_exact(k) = q_k (1 + out) / (1 + sum_j w_j (q_j - 1)),   q_k = tau_k alpha_k exp(d_k),
  d_k = ((m + c)^2 (1 + t)^2 - m^2) / (2 sigma'^2),
which includes the normalisation of P_C after all rejections. With phi(e) = (1 + e)^a - 1 - a e (convex,
phi(0) = 0) and eps = -1 off the support,
  R_a^(a-1) = 1 + sum_{k in Z} S(k) phi(eps_k)
  ln R_a <= [ sum_{38 points} S_hi(k) max(phi(eps_lo(k)), phi(eps_hi(k))) + (a - 1) out_hi ] / (a - 1).
The ideal normaliser is enclosed: it enters only through w (a ratio on the support) and out, and out is
bounded by two geometric tails starting at distance 18 - dc.

Enclosures used (`certify_c.py`):
- tau_k: 19 exact rationals times exp, by mpmath interval arithmetic. tau_k/tau_0 - 1 lies in
  [-0.00327, 0], reaching -3.5 * 10^-4 and -3.3 * 10^-3 only at z0 = 17, 18; never positive.
- alpha_k <= 1 + E, alpha_k >= 1 - E - 2^-64 exp(x')/ccs if x' < 63 ln 2 - 10^-6, else alpha_k >= 0 (this
  covers raw shift 63 with zc = 0 and every masked proposal). E = 9.13 * 10^-12 is the sum of:
  polynomial against exp(-r) on [-2^-30, ln 2 + 2^-30], 5.35 * 10^-12 relative (interval evaluation of the
  coefficient differences from the Taylor series on 4,096 subintervals, plus the Lagrange remainder);
  the constants LN2 and ILN2, which are 12-digit decimals, 3.55 * 10^-12 (64 |LN2 - ln 2| plus rounding);
  rounding of x in binary64, 2^-42; integer truncations in approxexp, below 2^-59. The floor and the "- 1"
  only lower alpha.
  The rounding bounds for x and r (five and three floating-point operations) are hand counts under IEEE
  round-to-nearest, not machine-checked.
- d_k, w_j, out: interval arithmetic over cells of (r', sigma', c, t). The sum over j uses
  sum_j w_j = 1, so only the small quantities q_j - 1 are multiplied by enclosed weights.
- phi(e) <= (a(a-1)/2) e^2 max(1, (1 + e)^(a-2)) is applied pointwise to the enclosed eps_k (Lagrange
  remainder), not to a global maximum.
The box: r' in [0, 1), sigma' in [SIGMIN, 1.77722 (1 + ds)] (CORRECTION: the script stopped at
1.7772159497 (1 + ds)(1 + 10^-9) = 1.77721605739, the leaf-lemma endpoint, below the literal 1.77722 (1 + ds)
printed here; 3.7 uses one endpoint, 1.7773, in both places), 128 x 128 cells, and (c, t) in 32 x 32 cells.
Status of the computation: the interval arithmetic over cells runs in binary64 numpy with every enclosure
padded outward by 10^-12 relative. It is a computer-assisted bound with explicit padding, not a formally
verified interval computation. Soundness test: the exact law of the code (integer arithmetic, 300-bit ideal)
at 3,000 points of the box including its corners gives at most 3.985 * 10^-12 against the bound
4.458 * 10^-12 (ratio 0.894); the continuous first-order value (a/2)(dc^2/sigma^2 + 2 ds^2) there is
3.98 * 10^-12.

**(d) Results.** Target per call: 2^-8 / (131,068 * 2,048) = 1.4552 * 10^-11.

| Tolerances (dc absolute, ds relative) | Bound on sup ln R_513 per call | Fraction of target | Certified |
|---|---|---|---|
| dc = 0, ds = 0 (revision C alone, all inputs in the box) | 1.3 * 10^-19 | 9 * 10^-9 | yes |
| observed maxima as tolerances: 2^-33.1, 2^-43.66 | 2.9 * 10^-18 | 2 * 10^-7 | yes |
| 2^-24, 2^-25 | 1.115 * 10^-12 | 0.077 | yes |
| **2^-23, 2^-24** | **4.458 * 10^-12** | **0.306** | **yes** |
| 2^-22.75, 2^-23.75 | 6.304 * 10^-12 | 0.433 | yes |
| 2^-23, 2^-23.5 | 6.518 * 10^-12 | 0.448 | yes |
| 2^-22.63, 2^-23.50 (the 3.5(d) equal split) | 8.164 * 10^-12 | 0.561 | yes |
| Frontier, centre only: 2^-21.69, 0 | 1.451 * 10^-11 | 0.997 | yes |
| Frontier, width only: 0, 2^-22.57 | 1.451 * 10^-11 | 0.997 | yes |
| Frontier, dc/sigmin = sqrt(2) ds: 2^-22.22, 2^-23.10 | 1.421 * 10^-11 | 0.977 | yes |
| 2^-22.20, 2^-23.075 | 1.472 * 10^-11 | 1.011 | no |

The frontier rows are the largest tolerances, to 0.01 bit, for which the computed bound stays below the
target; the true frontier is slightly further out because the bound is about 12% above the exact value.
Against the uncertified 3.5(d) figures: its single-error limits 2^-21.63 (centre) and 2^-22.50 (width) were
0.06 and 0.07 bits too generous; its equal split 2^-22.63 with 2^-23.50 does certify, because 3.5 added the
two errors linearly and they are in fact close to orthogonal.

**(e) Specification taken from this calculation** (the per-call figure and box in item 2 are superseded by the
certificate of 3.7: 4.757 * 10^-12, widths up to 1.7773; the tolerances are unchanged) (replaces items 1, 2, 4 and 6 of 3.5's list; items 3 and 5
stand):
1. Sampler: revision C-1.
2. At every call, for every accepted basis and every history: |mu' - mu| <= 2^-23 and
   |sigma'/sigma - 1| <= 2^-24, with SIGMIN <= sigma' in binary64 and sigma <= 1.77722. Then
   ln R_513 <= 4.458 * 10^-12 per call, 1.20 * 10^-3 = 2^-9.7 for the pool, 0.306 of the 2^-8 budget. Against
   the observed maxima (2^-33.11 and 2^-43.67) this leaves 10.1 bits for the centre and 19.7 bits for the
   width. The unused 0.69 of the budget is where the exact-recursion-against-forward-law ratio
   (about 2^-34 per extraction, 2^-17 for the pool, if item 5 of 3.5 is proved) has to fit.
3. Key-generation margin. Accept (f, g) only if the computed gs_norm <= 1.17^2 q (1 - 2^-21). If the
   binary64 gs_norm is within relative e_gs <= 2^-22 of exact (observed 2^-48.3; no uniform bound), then by
   the leaf lemma every exact leaf width is at least about sigmin (1 + 2^-22 - e_gs/2) >= sigmin (1 + 2^-23),
   so every binary64 width within 2^-24 (relative) of it is >= SIGMIN, and every exact width is <= 1.77722.
   That is the box of (c).
4. The first step still without support is unchanged in kind and now has numbers: a uniform rounding-error
   analysis of the pinned FFT, tree and recursion showing 2^-23 / 2^-24 at every call and e_gs <= 2^-22, for
   every accepted basis. Final rounding (3.5 item 3) and randomised FFT-Klein equivalence (item 5) follow it.

**(f) Key distribution after the margin.** Let K_0 be the law of (h, B) from the benchmark generator as
measured (threshold 1.17^2 q) and T the event that the computed gs_norm is <= 1.17^2 q (1 - 2^-21). The
generator rejects and resamples on the norm test, and the later tests (f and g invertible, NTRU equation
solvable) do not depend on the threshold, so the tightened generator outputs exactly K_1 = K_0 conditioned
on T. From here on dNTRU^x in 3.1 and 3.2 is the assumption for K_1: h drawn from K_1 against a uniform
unit. Relation to the earlier statement: the statistical distance between K_0 and K_1 is
p_gap = Pr_{K_0}[not T], so Adv_dNTRU^x(K_1) <= Adv_dNTRU^x(K_0) + p_gap for the same distinguisher.
p_gap has no measured or proved value. The only evidence (`gsnorm_margin.py`) is on (f, g) proposals that
pass the norm test, BEFORE the invertibility and NTRU-solve checks, so it is not a sample of K_0: of 3,000
proposals 195 pass (6.5%), all within 5% of the threshold and 116 within 1%. Extrapolating that density to a
2^-21 sliver gives about 2^-15, which is an order-of-magnitude indication for norm-passing proposals only.
So dNTRU^x for K_1 is its own symbolic assumption, made directly and not derived from the K_0 one. K_1 is the
same generator with the constant 1.17^2 replaced by 1.17^2 (1 - 2^-21), so I see no reason for it to be a
weaker or stronger assumption than K_0, but that is a judgement, not an argument. The six benchmark keys of
3.4 were generated under K_0; their gs_norm ratios to the threshold are 0.9706 to 0.9962
(`leaf_lemma_check.json`), so all six also pass the tightened test and lie in the support of K_1.
The assumption remains symbolic either way; no estimate of dNTRU^x at q = 8,380,417 is offered here.

**(g) What this does and does not establish.** Established, subject to the status note in (c): for
revision C and any inputs meeting item 2 of (e), one direct order-513 bound per call, with normalisation
after rejection and the full ideal support. Not established: that the code meets item 2 (only observed, on
six keys); the gs_norm error; the final rounding; randomised FFT-Klein equivalence; constant-time behaviour
of any implementation. The 2^-123.75 figure of 3.3 stays conditional on the illustrative inner probability
2^-128 and on all of these. Attribution of the benchmark (corrected 2026-12-11): the extraction benchmark of 5a (`extract_bench.py`)
calls the original pinned FFT sampler, not revision C-1, and generates keys with the original threshold
1.17^2 q, not the tightened one. The 228 MiB figure is the measured baseline for that configuration. No
measurement of C-1 extraction under K_1 exists; the retry test of (b) compares the two integer samplers on
shared streams only.

### 3.7 Certificate for C-1 at 2^-23 / 2^-24 (added 2026-12-11 after Ng's review of 3802d80; mine, no reader yet)

Two discrepancies in 3.6 found by Ng, both confirmed, and the padding replaced. Code: `extract/cert_c1.py`;
output `cert_c1_128_128_16.json`; soundness test `cert_c1_check.py`.

**(a) Statement certified.** Let mu', sigma' be binary64 with |mu'| < 2^52 and
SIGMIN = 1.298280334344292 <= sigma' <= STOP = 1.7773 (both the binary64 values), and let mu, sigma be reals
with |mu' - mu| <= 2^-23 and |sigma'/sigma - 1| <= 2^-24. Let P_C be the output law of
`samplerz_c.samplerz(mu', sigma', SIGMIN)` on uniform bytes. Then
  ln R_513(P_C || D_{Z, mu, sigma}) <= 4.757092411243042 * 10^-12   (as a short literal bound: <= 4.758 * 10^-12).
The same box is written in the checker (constants SIGMIN, STOP, DC, DS; the grids are asserted to end exactly
on them). STOP covers every width the specification allows: exact widths are at most 1.7772159497 by the
leaf lemma, so binary64 widths are at most 1.7772159497 (1 + 2^-24) < 1.77722011 < 1.7773.

**(b) Rounded fractional centre (Lemma F).** The code computes s = floor(mu') and r_f = fl(mu' - s). The exact
difference lies in [0, 1), so r_f lies in the closed interval [0, 1] and |r_f - (mu' - s)| <= 2^-54 (half an
ulp below 1). Example: mu' = -2^-55 gives s = -1, r_f = 1.0. The sampler's law depends on mu' only through
(s, r_f), so the derivation of 3.6(c) is repeated with the effective centre s + r_f:
  m = k - r_f,   c = (s + r_f) - mu,   |c| <= 2^-23 + 2^-54,
and the checker sweeps r_f over [0, 1] including both endpoints. With r_f = 1 and k = -18 the distance
|z - r| reaches 19, which is the value used in the bounds below.

**(c) Arithmetic of the checker.** Every real quantity is an interval with binary64 endpoints. The only
machine properties used: +, -, *, / are correctly rounded, so the exact result lies between the two
neighbours (`nextafter`) of the computed one, and every operation steps outward by one; comparisons, min,
max, negation are exact. No library exp, log, pow or numpy reduction touches an enclosed quantity: exp is a
degree-18 Taylor polynomial at x/256 with an explicit remainder followed by 8 interval squarings, expm1 the
same polynomial without the constant term, and sums are explicit loops of interval additions. Constants that
need a transcendental function (tau_k, ln 2, the polynomial error) come from mpmath's interval context at
200 bits and are widened outward on conversion. The numpy padding of 3.6 is gone. This is directed-rounding
interval arithmetic implemented in Python by me; it is not a formally verified library, and it relies on
numpy's binary64 operations being IEEE-correct on this machine. A self-test checks the enclosures of exp
(20,000 points), expm1 and the four operations against 300-bit values.

**(d) Rejection exponent, operation by operation.** u = 2^-53. x' is the real exponent
m^2/(2 sigma'^2) - z0^2 c0 with m = z - r_f and c0 the binary64 constant INV_2SIGMA2; x' >= 0 on the box.

| Step in the code | Error model | Bound |
|---|---|---|
| `z - r` | one rounding | factor (1 + u) |
| `(...) ** 2` | square of the above, pow within 1 ulp | (1 + u)^2 (1 + 2u) |
| `dss = 1 / (2 * sigma * sigma)` | 2 sigma exact, two roundings | (1 + u)^2 |
| product with dss | one rounding | (1 + u) |
| `(z0 ** 2) * INV_2SIGMA2` | integer exact, one rounding | u * 324 c0 |
| `x -= ...` | one rounding | u |x| |
| Total, Lemma X | |x_fp - x'| <= E_X, using |m| <= 19, sigma' >= SIGMIN | 1.06 * 10^-13 |
| `s = int(x * ILN2)` | if s <= 63 then x_fp in [s/(ILN2 (1+u)), (s+1)/(ILN2 (1-u))) | gives the range of r |
| `r = x - s * LN2` | one rounding of s LN2, one of the difference, and 63 |LN2 - ln 2| | E_R = 3.45 * 10^-12 |
| range of r_fp | from the two rows above | [-3.9 * 10^-11, 0.693147180563] |
| `int(x * 2^63)` and the 12 Horner steps | each step: floor < 1 unit, and 2^-63 y_i <= 1 + 2^-29 | <= 6.52 units of 2^-63 |
| polynomial against exp(-rho) on [-2^-30, ln 2 + 2^-30] | interval evaluation on 4,096 subintervals plus Lagrange remainder | 2.674 * 10^-12 absolute |
| `ccs` scaling, final floor, `- 1`, `>> s` | at most 3 units of 2^-64 lost, never gained | lowers alpha by <= 2^-62 exp(x')/ccs |

Result (Lemma A): for raw shift <= 63,
  alpha_k - 1 in [-8.906 * 10^-12 - 2^-62 exp(x')/ccs_min, 8.906 * 10^-12],   ccs_min = 0.73047,
and a raw shift >= 64 forces alpha_k = 0 (not conversely: at width 1.35, centre 0.095, z0 = 17, b = 1 the raw
shift is 63 and the threshold is already 0; the lower enclosure permits 0 there). The checker uses the first enclosure only in cells where
x' < 63 ln 2 - 10^-6 for certain (which forces raw shift <= 63, asserted with E_X), and alpha_k in
[0, 1 + 8.906 * 10^-12] otherwise. The scaling constant int(ccs 2^63) is the same for all 38 outputs of a call
and cancels. The one library fact assumed and not proved here is that C `pow(y, 2.0)`, which Python calls for
`** 2`, is within 1 ulp. The table of 3.6(c) had E = 9.13 * 10^-12; the per-operation count gives 8.91.

**(e) Result.** Grid 128 x 128 cells in (r_f, sigma') and 16 x 16 in (c, t); 443 s on 8 cores.

| Quantity | Value |
|---|---|
| Enclosure failures | none |
| ln R_513 per call, upper bound | 4.757 * 10^-12 (target 1.4552 * 10^-11; 0.327 of it) |
| Cell attaining it | r_f in [0.2188, 0.2266], sigma' in [1.29828, 1.30202], c and t at the corner of the box |
| Pool, 268,427,264 calls | ln R_513 <= 1.2770 * 10^-3 = 2^-9.61 |
| Budget left of 2^-8 | 2.6293 * 10^-3 = 2^-8.57 (67.3%) |
| Coarser grids, same code | 9.018 * 10^-12 (16, 16, 4) and 5.648 * 10^-12 (64, 64, 8): both already below target |
| Soundness test, 3,000 exact laws incl. mu' = -2^-55 and sigma' = STOP | largest 3.9853 * 10^-12 (0.838 of the bound) |

The bound is larger than 3.6's 4.458 * 10^-12 because the box is larger (r_f = 1, widths to 1.7773), the
(c, t) grid is coarser and every operation is rounded outward; the exact maximum found is unchanged
(3.985 * 10^-12, at sigma' = SIGMIN with both perturbations at their limits).

**(f) Budget for the exact-recursion comparison.** The remaining 2.629 * 10^-3 of pool ln R_513 is what the
comparison of the exact-arithmetic recursion with the forward-sampled law may use, together with any
allowance for final rounding. Per extraction that is 2.006 * 10^-8 = 2^-25.57. The estimate of 3.4 for that
step, if randomised FFT-Klein equivalence is proved, is about 2^-34 per extraction, 2^-17 for the pool. Note
the composition: this remainder is additive in ln R only if the two steps are bounded jointly or the
recursion step is a pointwise ratio bound; two separate order-513 divergences through an intermediate law do
not add (3.5).

**(g) Not covered.** That the binary64 FFT, tree and recursion deliver inputs inside the box of (a) for every
accepted basis (only observed); the gs_norm error; final rounding; FFT-Klein equivalence; the pow assumption
in (d); any constant-time property. The 2^-123.75 figure stays conditional as before.

### 3.8 The basis-dependent part: gs_norm and the leaf widths (added 2026-12-11; mine, no reader yet)

Question (Ng): for the tightened generator, derive |gs_norm64/gs_norm - 1| <= 2^-22 and, for every leaf,
|sigma'/sigma - 1| <= 2^-24 with SIGMIN <= sigma' <= STOP; say what follows from the acceptance test and what
needs the solver. Answer: neither bound follows from the acceptance test, and the solver's reduction gives a
bound that is about 4 bits short in the worst case. I give the two inequalities I cannot justify and a
per-key certificate that replaces them (`extract/tree_cert.py`). Nothing here samples an identity.

Notation: z_j the N roots, w_j = |f(z_j)|^2 + |g(z_j)|^2, u = 2^-53, T the norm threshold.

**(a) What is exact or follows from exact inequalities.**
1. ||(f, g)||^2 in `gs_norm` is computed on Python integers: exact.
2. IF the exact inequalities mean(w) <= T and q^2 mean(1/w) <= T hold with T = 1.17^2 q (1 - 2^-21), then by
   the leaf lemma (3.5a) every exact leaf width lies in [sigmin (1 + 2^-22), 1.77722), and since each term of
   a mean of N positive numbers is at most N times the mean, q / (1.3689 N) <= w_j <= 1.3689 N q for every j.
   So max w / min w <= (1.3689 N)^2 = 2^20.9. On the six keys it is 2^6.1 to 2^8.0.
3. The exact root pivots are w_j and q^2 / w_j for ANY (F, G) with fG - gF = q. The exact pivots and leaf widths
   do not depend on which solution (F, G) is used. The rest of the exact tree does: the root multiplier
   L10 = G10 / w becomes L10 + c under (F + c f, G + c g), and the sampler uses it in t0 + (t1 - z1) L10
   (corrected 2026-12-11 after Ng; the earlier text said the whole exact tree is invariant). The binary64
   pivots depend on (F, G) as well. The centre analysis in 3.9 uses the (F, G) the solver returned.

**(b) First inequality I cannot justify: the binary64 norm test implies the exact one.** The second quantity
is computed as q^2 times the squared norm of the coefficients of adj(g)/(f f* + g g*) and adj(f)/(f f* + g g*),
with f f* + g g* formed in coefficient form by two binary64 FFT multiplications (transform, multiply, inverse transform) and
then transformed again inside each of the two divisions. The absolute error of the computed w_j is of order u * (constant) * log N * sum_i w_i, about 10^-5
here, the same at every root. A relative error bound at root j therefore needs a lower bound on w_j. Item
(a)2 supplies one, but only from the exact inequality, which is the conclusion wanted: the argument is
circular. Stated as the missing inequality:
  binary64 test passes  =>  min_j w_j >= w_floor,   with w_floor far above the absolute FFT error.
Without it, an (f, g) with some w_j below the error level makes the exact quantity large while the computed
term w_j / fl(w_j)^2 can stay small. I have no example of such an (f, g) and expect them to be extremely rare
(w_j is a sum of four squares of scale q), but the acceptance test does not exclude them, so "e_gs <= 2^-22
for every accepted key" is not proved. Given the exact inequalities instead, the bound from (a)2 is
u * const * log N * (1.3689 N)^2 = const * 2^-28.8 per transform; with these transforms chained and unevaluated
constants this is borderline against 2^-22, so even the conditional statement is not established by a
worked constant. Observed: 2^-48.3 to 2^-52.4 on four keys (on the other two the integer norm is the larger
quantity and the test is exact).

**(c) Second inequality I cannot justify: the leaves under q^2/w.** The root step computes
  D11_j = G11_j - |G10_j|^2 / G00_j,   G11_j = |F(z_j)|^2 + |G(z_j)|^2,   G10_j / G00_j = k(z_j),
  k = (F f* + G g*) / (f f* + g g*)   (the Babai coefficient of (F, G) relative to (f, g)),
and exactly G11_j = q^2/w_j + |k(z_j)|^2 w_j. The subtraction cancels by the factor
  kappa_j = G11_j / D11_j = 1 + |k(z_j)|^2 w_j^2 / q^2,
so the relative error of the computed D11_j, and of every leaf below it, is of order u * kappa_j. As Ng says,
fG - gF = q and the norm test put no bound on k: (F + c f, G + c g) passes both for every integer c.
Measured on key 101 with exactly that substitution (`tree_cert_shift.json`); the exact pivots and widths are identical
in every row:

| c | max kappa | largest binary64 width error | within 2^-24 |
|---|---|---|---|
| 0 (solver output) | 2^13.9 | 2^-44.7 | yes |
| 2^6 | 2^17.6 | 2^-40.6 | yes |
| 2^10 | 2^25.4 | 2^-30.7 | yes |
| 2^13 | 2^31.3 | 2^-26.9 | yes |
| 2^16 | 2^37.3 | 2^-20.2 | no |
| 2^20 | 2^45.3 | 2^-10.2 | no |

So the width bound needs roughly kappa_j <= 2^31 at every root, with a margin still to be fixed by a real
error analysis of the FFTs, the 15-digit root constants and the nine tree levels below.

What the pinned solver gives. `reduce` leaves its loop only when the computed k rounds to 0 (the other exit,
Size < size, cannot occur at the top level because both sizes are max(53, .) and f, g fit in 53 bits, so size = 53 <= Size and
f_adjust = f; F_adjust = F once F, G fit in 53 bits, as they do for the returned values on the six keys). So every coefficient of the computed k is at most 1/2 in absolute value. The true
coefficients are then at most 1/2 + eta, where eta is the error of that binary64 computation, whose bound
again needs min_j w_j (it divides by w_j). Taking eta as small, |k(z_j)| <= N/2 (sum of N coefficients), and
with (a)2,
  kappa_j <= 1 + (N/2)^2 (1.3689 N)^2 = 2^38.9.
That is the bound available from the acceptance test plus the solver's exit condition, and it is not enough:
the table shows the tolerance failing between 2^31 and 2^37. The missing inequality is
  |k(z_j)| w_j / q <= about 2^15   for every root j of every accepted key,
against a provable 2^19.4. Typical values are far inside: |k(z_j)| is at most 19.8 to 26.7 on the six keys
(coefficients up to 0.4997, as the exit condition predicts), w_j/q at most 6.4, kappa at most 2^13.9.
The leaves under w do not involve (F, G) at all; their error is governed by max w / min w within paired
entries (the harmonic mean is formed by the same kind of subtraction), bounded by 2^20.9 under (a)2, which
looks sufficient but I did not carry the constants through.

**(d) Repair: certify each key instead.** `tree_cert.py` takes the integer (f, g, F, G) and the binary64 tree
the pinned code built, and decides with interval arithmetic (mpmath interval context, 320 bits, complex
numbers as pairs of intervals, the pinned fft / split / LDL recursion mirrored operation by operation):
- C0: fG - gF = q, in exact integer arithmetic.
- C1: ||(f, g)||^2 <= T (integers) and the upper end of the enclosure of q^2 mean(1/w) is <= T,
  T = fl(1.17^2 q)(1 - 2^-21). This replaces the binary64 norm test, so (b) is not needed.
- C2: for each of the 1,024 leaves, SIGMIN <= sigma' <= STOP = 1.7773 on the binary64 values, and
  |sigma'/sigma - 1| <= 2^-24 for every sigma in the enclosure of the exact width. This replaces (c).
A key is accepted only if all hold. The certificate is about the tree actually stored, including the
15-digit root constants and whatever (F, G) the solver returned. It relies on mpmath's interval arithmetic
being correct; it is not formally verified. 3.3 s per key in Python.

| Key | C1: q^2 mean(1/w) / T | gs_norm64 error | max w / min w | max kappa | Largest width error | sigma' - SIGMIN, min | STOP - sigma', min | Certified |
|---|---|---|---|---|---|---|---|---|
| 101 | 0.99504 | 2^-48.3 | 2^6.8 | 2^13.9 | 2^-44.7 | 0.0032 | 0.0045 | yes |
| 102 | 0.98267 | 2^-49.2 | 2^6.5 | 2^12.3 | 2^-45.1 | 0.0114 | 0.0156 | yes |
| 103 | 0.99619 | 2^-48.9 | 2^6.5 | 2^12.6 | 2^-44.4 | 0.0025 | 0.0035 | yes |
| 104 | 0.96702 | exact (integer norm larger) | 2^7.5 | 2^12.3 | 2^-44.3 | 0.0095 | 0.0131 | yes |
| 105 | 0.95991 | exact (integer norm larger) | 2^6.1 | 2^12.0 | 2^-43.7 | 0.0097 | 0.0133 | yes |
| 106 | 0.97058 | 2^-52.4 | 2^8.0 | 2^11.7 | 2^-44.8 | 0.0195 | 0.0264 | yes |

These are six keys generated under the original test; they show the certificate passes with about 20 bits to
spare on them, not how often it would reject.

**(e) Key distribution with the certificate.** The solver is deterministic, so C0, C1, C2 are a
deterministic predicate A(f, g) on the proposal. The certified generator (propose (f, g); require C1, f and g
invertible, solver succeeds, C2; else resample) outputs K_2 = the proposal law conditioned on A. From here on
dNTRU^x in 3.1 and 3.2 is the assumption for K_2, a uniform unit against h = g/f with (f, g) from K_2. It is
its own symbolic assumption. K_2 is not K_1 conditioned on an event of known probability: C1 and the binary64
test can disagree within about 2^-48 of the threshold and on any (f, g) of the kind described in (b), and the
rejection rate of C2 was unknown here (0 of 6; measured later, 3.9f). C2 depends on the secret (F, G), so only the key generator can run
it; the proof conditions on an honest generator, as it already does. The extraction benchmark of 5a was not
rerun: it still uses the original generator and sampler, and 228 MiB remains that baseline.

**(f) Status.** With the certified generator, the box of 3.7(a) holds for the tree of every accepted key,
by a per-key computation instead of a uniform proof. What a uniform proof would need is in (b) and (c). Not
touched here: the centre error over every reachable integer history (next), final rounding, randomised
FFT-Klein equivalence, and the hardness terms; 2^-123.75 stays conditional.

### 3.9 Centre error over all targets and histories (added 2026-12-11; mine, no reader yet)

Question (Ng): for every certified key, every identity-hash output and every integer history reachable under
C-1, show |mu' - mu| <= 2^-23 and |mu'| < 2^52 at all 2,048 calls, mu being the exact centre on the same
preceding integers. Result: a per-key checker (`extract/centre_cert.py`), not a uniform proof.
- For the pinned target computation the enclosure is 2^-20.7 to 2^-21.3 on the six keys, 3.3 to 5.0 times
  the tolerance. This is inconclusive, not a reachable violation: the largest error I could produce is
  2^-32.3.
- With the target reduced modulo the integers in exact arithmetic before the FFT (extraction revision E-1,
  defined in (e)), the enclosure is 2^-27.0 to 2^-28.2 on the six keys, 16 to 36 times inside the tolerance.

**(a) Setting.** u = 2^-53. Norm of a vector x of n FFT values: ||x|| = sqrt(sum |x_j|^2 / n), which is the
Euclidean norm of the coefficient vector; split and merge with exact roots are isometries between ||x|| and
the pair norm sqrt(||x0||^2 + ||x1||^2). Rounding model: binary64, round to nearest, no underflow, and
|fl(xy) - xy| <= sqrt(5) u |xy| for the complex product (Brent, Percival, Zimmermann), CPython's formula
without fused multiply-add. Multiplications by 0.5, i and -i are exact. The root tables are 15-digit
constants: eps_w(n) = max |w' - w|, up to 6.54 u, enters every split and merge of size n >= 4. Per-level
constant c(n) = eps_w(n) + (1 + sqrt 5) u (9.32 u at n = 1024), c(2) = u. Precisely (clarified after the
second reader, 3.11i): c(n) bounds the pair norm of the output error of a split relative to the norm of its
COMPUTED input, and the error of a merge relative to the pair norm of its COMPUTED children; the exact
constant is (1 + u)(1 + eps_w)(1 + sqrt 5 u) - 1, which exceeds the first-order value by a relative 2.7e-16,
and the checker multiplies c(n) by 1 + 2^-40 to cover that. A cascade of merges up to size n
has relative error rho(n), rho(2) = 0, rho(n) = (1 + rho(n/2))(1 + c(n)) - 1; rho(1024) = 76.1 u.
rho(2) = 0 holds because both uses (the FFT of an integer vector, the merge of sampled integers) have
integer inputs and the size-2 root is exactly i; a size-2 merge of general complex inputs would have error u.

**(b) Two exact facts used.** Both follow from G = L D L* at a node and from the split identity
(1/n) sum_j X_j |x_j|^2 = (1/(n/2)) sum_i (x0, x1)_i G_child,i (x0, x1)_i^*.
1. Residual. For exact inputs t and returned integers z at a node, with rho_l = (exact centre) - z at each
   call below it: (1/n) sum_j (t - z)_j G_j (t - z)_j^* = sum over the leaves below of d_l (rho_l,a^2 +
   rho_l,b^2). Hence ||t1 - z1|| <= rho_max sqrt(2 sum_{leaves under D11} d_l / min_j D11_j), with
   rho_max = 19 + (centre error), since C-1 returns z with |z - mu'| <= 19.
2. Gain. The exact centres are affine in the node input for fixed integers. An error e in the input pair
   changes the centre at a leaf l below by at most ||e|| sqrt(lambda_max(G_node) / d_l). For a child built from
   a pivot vector X, the eigenvalues of its Gram matrix at slot i are X_2i and X_2i+1, so lambda_max = max X.
   At the root the checker uses the trace G00 + G11 as an upper bound of lambda_max. The errors e are arbitrary
   complex vectors, not FFTs of real polynomials; the bound still applies because the split identity holds
   slot by slot for any complex x and the centre is a real part, |Re x| <= |x| (3.11i).

**(c) Error terms at one node** (computed inputs t0', t1' with errors e0, e1; stored multiplier l', exact l;
R1 the residual bound of (b)1; T0, T1 bounds on the exact input norms):
- split of t1': c(n) ||t1'||, an input error of the second child;
- z1' assembled by the merges: ||z1' - z1|| <= rho(n) (T1 + R1);
- t0b' = fl(t0' + fl(fl(t1' - z1') l')) against the exact step applied to the same erroneous input,
  t0 + e0 + (t1 + e1 - z1) l: the difference omega satisfies
  ||omega|| <= max|l' - l| (R1 + ||e1||) + max|l'| rho(n)(T1 + R1) + (1 + sqrt 5) u max|l'| ||t1' - z1'||
              + u ||t0b'||;
- split of t0b': c(n) ||t0b'||; omega and this are input errors of the first child, whose exact input has
  norm at most T0 + max|l| R1.
The centre error at a leaf is at most the sum, over the nodes on its path, of (gain of the child entered) x
(input error created at that node), plus the target error carried from the root. The checker also runs the
plain recursion ||e0b|| <= ||e0|| + max|l'| (||e1|| + ...) to bound the computed magnitudes, and uses whichever
of the two bounds is smaller at each child. max|l'|, max|l' - l|, the pivots and leaves come from the stored
binary64 tree and the interval tree of the same key (as in 3.8d). The induction is over the call order: the
bound at a call uses rho_max only for integers already returned; the checker requires the final bound to be
at most 2^-20, the allowance built into rho_max.

**(d) Pinned target.** t = (fft(c) fft(-F) / q, -fft(c) fft(-f) / q), c any vector in [0, q)^N, so
||c|| <= (q - 1) sqrt N and ||t0|| <= max|F(z_j)| sqrt N, ||t1|| <= max|f(z_j)| sqrt N: up to 2^22.1 and 2^17.6.

| Key | max \|L10\| root | max \|L10' - L10\|, all nodes | Bound on \|mu' - mu\| | Bound / 2^-23 | Bound on \|mu'\| | Result |
|---|---|---|---|---|---|---|
| 101 | 26.65 | 2^-39.1 | 2^-20.67 | 5.02 | 2^22.1 | inconclusive |
| 102 | 26.26 | 2^-39.1 | 2^-21.04 | 3.88 | 2^21.4 | inconclusive |
| 103 | 25.12 | 2^-39.1 | 2^-21.07 | 3.81 | 2^21.2 | inconclusive |
| 104 | 22.79 | 2^-39.8 | 2^-20.93 | 4.20 | 2^21.7 | inconclusive |
| 105 | 19.84 | 2^-38.8 | 2^-21.27 | 3.32 | 2^21.4 | inconclusive |
| 106 | 20.63 | 2^-39.1 | 2^-21.24 | 3.38 | 2^21.1 | inconclusive |

|mu'| < 2^52 holds with 30 bits to spare. First operation whose bound alone exceeds the tolerance: at the
root, the product of L10 with the merged z1, i.e. the error of the nine merge levels that assemble z1,
multiplied by the root multiplier:
  (gain of the first child) x max|L10'| (19.8 to 26.7) x rho(1024) (76.1 u) x (||t1|| + R1)  =  2^-22.85 to 2^-23.28,
above 2^-23 by itself on four of the six keys (101 to 104). On key 101 the same term at sizes 512, 256, 128
adds 2^-24.0, 2^-24.6, 2^-25.2: there the input norm is that of t0, about 2^22, and max|L10| is below 1.
Why this is inconclusive and not a violation: the bound takes ||c|| at its maximum together with the largest
|f(z_j)| and |L10| over the slots and assumes every rounding error aligned. Observed on key 101
(`centre_test_seed101.json`, 200-bit replay on the same integers): 2^-34.1 on 20 hashed identities, 2^-33.8 for
c = (q-1, ..., q-1), and 2^-32.3 for c aligned with the slot of largest |F(z_j)| (centres up to 107,835).
I have no target or history that comes within 9 bits of the tolerance, and no proof that none exists.
Tightening the enclosure (per-slot instead of maximum norms; exact root constants would remove 6.5 u of the
9.3 u) might recover the factor 3.3 to 5; I did not pursue it because (e) removes the large quantity itself.

**(e) Extraction revision E-1: reduce the target before the FFT.** Replace the target by
  u0 = (-c F) mods q,  u1 = (c f) mods q   (ring products in exact integer arithmetic, coefficients reduced
  to [-q/2, q/2]),   t = (fft(u0) / q, fft(u1) / q),
run the same recursion, and output s = (u0 g + u1 G, -u0 f - u1 F) / q - z B (the division is exact).
In exact arithmetic t differs from the pinned target by an integer vector m, every centre shifts by the
corresponding integer, and D_{Z, mu + k} = k + D_{Z, mu}; so z + m has the law of the pinned z and s has the
same law. This equivalence is for the exact recursion only; the binary64 executions differ. Now
||t0||, ||t1|| <= sqrt(N) / 2 = 16 whatever c is, and the intermediate norms are set by the residual bound.

| Key | Bound on \|mu' - mu\| | Bound / 2^-23 | Bound on \|mu'\| | Largest term | C3 |
|---|---|---|---|---|---|
| 101 | 2^-27.31 | 0.051 | 2^15.4 | stored L10 error x residual, size 512: 2^-27.8 | yes |
| 102 | 2^-27.52 | 0.044 | 2^15.3 | same, 2^-28.2 | yes |
| 103 | 2^-27.23 | 0.053 | 2^15.3 | same, 2^-27.8 | yes |
| 104 | 2^-27.30 | 0.051 | 2^15.2 | same at size 1024, 2^-28.1 | yes |
| 105 | 2^-28.15 | 0.028 | 2^14.9 | same, 2^-28.9 | yes |
| 106 | 2^-27.03 | 0.061 | 2^15.1 | same, 2^-27.3 | yes |

Test C3 for a key: the E-1 bound is at most 2^-23 (and at most 2^-20, and
the |mu'| bound and every intermediate NORM below 2^52; corrected after the second reader, 3.11i: the
checker's `maxabs` bounds norms, so single entries are bounded by sqrt(N) times it, below 2^57, which
excludes overflow; the archived values are 2^14.9 to 2^15.4, entries below 2^20.4. The theorem's
|mu'| < 2^52 is tested on the scalar bound and is unaffected; |z| < 2^53 follows from it).
Observed with E-1 on key 101, the same 25 points: largest centre error 2^-38.2, centres up to 72, the
preimage relation s1 + s2 h = c holds in all 25, and ||s|| is 193,393 to 206,196 as for the pinned target.
Cost: two exact ring products per extraction (q = 1 mod 2N, so a number-theoretic transform applies); not
benchmarked. The same change removes the large cancellation in the final step z B, which is not analysed here.

**(f) Key distribution: the specified generator (adopted 2026-12-11, replaces K_2 and the earlier K_3).**
C3 is again a deterministic predicate on (f, g) through the solver's (F, G) and the stored tree. The
generator is fixed as code, `extract_e1.keygen_certified`:

    repeat:  X = (f, g, F, G) <- extract_bench.keygen(rng)      (a fresh output of the base generator)
             if extract_e1.setup(X) returns a state: output (state, h = g f^-1 mod q)
             (on refusal, draw a fresh X; nothing of the refused candidate is kept)

Write S(X) for "setup returns on X, on the specified platform" (the rounding model of (a); the binary64 tree,
hence S, is platform-dependent). Candidates are independent, so the generator samples K = the law of X
conditioned on S(X). The base generator supplies what setup does not check: the binary64 test
gs_norm(f, g) <= 1.17^2 q, f and g invertible mod q (so h exists and is a unit), and (F, G) being the pinned
solver's output for (f, g). setup supplies C0, C1, C2, C3 on the tree it built, and the returned state holds
that same tree, which extract uses; the public key is computed from the f and g of that state. C1 is an
admission condition; the per-key sampler argument of 3.11 uses C0, C2 and C3 only. dNTRU^x is assumed
directly for K: distinguish h = g f^-1 with (f, g) from K from a uniform unit of R_q. It is its own symbolic
assumption, not derived from the assumption for any earlier key law. Every statement "for every admitted
key" means: for every output of `keygen` on which S holds. All six saved keys pass C3 under E-1 and none passes it under the pinned target.

Refusals measured (`extract/gen_measure.py 104 8`, `gen_measure_104.json`, 2026-12-11): 104 candidates, each
from its own generator (SeedSequence 2026121101, spawned), one `keygen` output and one `setup` call each, no
retry, so refused candidates would be counted.

| Quantity | Value |
|---|---|
| Raw proposals (f, g) drawn by `keygen` | 2,009 (1 to 86 per candidate) |
| Candidates reaching `setup` | 104 |
| Refusals by `setup` | 0 |
| `keygen` time, summed over candidates | 12,667 s (121.8 s per candidate) |
| `setup` time, summed over candidates | 1,122 s (10.8 s per candidate) |
| Wall time, 8 processes | 1,752 s |

With 0 refusals in 104 independent candidates, the one-sided 95% upper limit on the refusal rate is
1 - 0.05^(1/104) = 2.84%. This is not zero and says nothing about rarer events. The margins are smaller than
on the six saved keys: the largest C3 bound among the 104 is 2^-25.26 (tolerance 2^-23; the six keys gave
2^-27.03 at worst), the largest width error 2^-42.9. The states returned for candidates 0 to 3 were used to
extract two identities each; the preimage relation held. `keygen_certified` itself was run once with the
first setup call forced to refuse: it drew a fresh candidate and returned a state that extracts correctly.
Timings are Python on a shared 8-core machine with all cores busy; they are not a C cost.

**(g) What this does and does not establish.** For a key passing C0 to C3 and extraction E-1 with sampler
C-1: every centre passed to SamplerZ is within 2^-23 of the exact centre on the same integers and below 2^52
in magnitude, for every c in [0, q)^N and every reachable history, given the rounding model in (a), the
interval tree (mpmath, not formally verified) and my derivation in (b) and (c), which nobody has checked.
Together with C2 this puts every SamplerZ input in the box of 3.7(a). Underflow and the outward rounding of the bound itself are handled in 3.10(b). Not covered: a platform that
contracts products into fused operations in a way the model does not bound, an implementation that rebuilds
rather than reuses the checked tree, the final rounding, randomised FFT-Klein equivalence, the hardness
terms. No extraction has been benchmarked with C-1, E-1 or certified keys; 228 MiB remains the original
baseline and 2^-123.75 stays conditional.

### 3.10 Reference extractor E-1/C-1, final rounding, and C3's numerics (added 2026-12-11; mine, no reader yet)

Adopted by Ng as the research specification: reduced target E-1 with sampler C-1.

**(a) Translation lemma and the exact output.** Write v = (-c F, c f) (ring products over Z), u = v mods q
coefficientwise, m = (v - u) / q, an integer vector. B = [[g, -f], [G, -F]], so
v B = (-cFg + cfG, cFf - cfF) = (q c, 0): the pinned target is v/q and (v/q) B = (c, 0).
Lemma. In the exact recursion with leaf sampler D_{Z, mu, sigma}, for every integer vector m and every z,
Pr[ffSampling(t + m) = z + m] = Pr[ffSampling(t) = z], and each centre in the run (t + m, z + m) equals the
corresponding centre in the run (t, z) plus the matching coefficient of m.
Proof, by induction on the node size. At the two leaf calls the centres are the inputs themselves and
D_{Z, mu + k, sigma}(z + k) = D_{Z, mu, sigma}(z). At a node, split is linear and maps the FFT form of an
integer polynomial to those of its even and odd coefficient halves, so the second child receives
split(t1) + (integer vector) and by induction returns z1 + m1 with the probability of z1. The first child's
input is t0 + m0 + (t1 + m1 - z1 - m1) L10 = t0b + m0: the residual t1 - z1 is unchanged, and induction
applies again. Merge is linear.
Consequence. Coupling the reduced-target history z with the pinned-target history z + m gives the same pair
  s = (c, 0) - (z + m) B = (v - q (z + m)) B / q = (u - q z) B / q,
and (u - q z) B = q [(c, 0) - (z + m) B] is divisible by q coefficientwise. The lemma is about the exact
recursion; the binary64 runs of the two targets are different computations.
Final rounding: in E-1 the output is this integer formula applied to the returned integers. No
floating-point value is rounded to produce s, so the obligation "the rounded z B equals the exact z B" does
not exist for this revision. What remains between the code and the ideal law is the per-call bound of 3.7
on inputs certified by C2 and C3, and FFT-Klein equivalence.

**(b) C3's numerics (`centre_cert.py`, revision 2).**
- Outward rounding. The constants eps_w, c(n), rho(n), every quantity of the bound recursion of 3.9(c), the
  maxima taken from the interval tree and the comparison with 2^-23 are now evaluated in mpmath interval
  arithmetic; the reported bound is an upper endpoint. abs() of a stored binary64 multiplier is a rounded
  hypot and is multiplied by 1 + 2^-40.
- Underflow (rewritten 2026-12-11 after Ng: the earlier text used multiplier and gain ceilings that the
  acceptance predicate does not check; none is needed. Exponents corrected the same day after the second
  reader, 3.11i: an earlier version claimed 2^-1073 per complex product, which does not follow because the
  sqrt(5) u theorem is proved for the whole product without underflow and is not a sum of per-operation
  errors). I do not exclude underflow; it is bounded.
  - Real operations. Binary64 sums and differences are exact when the result is subnormal. A real product
    or quotient with result below 2^-1022 has an additional absolute error of at most 2^-1075.
  - Complex product. Compare with the same computation in an unbounded exponent range. An underflowing real
    product differs between the two by at most 1.5 * 2^-1075. If the other product of that component is at
    least 2^-960, the change is far below a quarter ulp of it and both computations return the same sum.
    Otherwise both products are below 2^-960, the sum is below 2^-959 and the two results differ by at most
    one ulp, 2^-1012, plus the change. So a complex product moves by at most p = 2^-1011 in modulus beyond the
    sqrt(5) u bound, in every slot and hence in the norm.
  - Where the allowance enters. 2^-1000 is added where each error is CREATED, before any key-dependent factor
    is applied. The creation points and their underflow contributions:

    | Creation point | Operations that can underflow | Contribution |
    |---|---|---|
    | split of t1 | one product by 0.5 (2^-1074), one by a root (p) | < 2^-1010 |
    | merged z1; E-1 target FFT | merge cascade, at most ten levels | < 75 p < 2^-1004 |
    | division of the target FFT by q | one quotient per component | 2^-1074 |
    | product by L10' | one complex product | p = 2^-1011 |
    | sum forming t0b | none (exact when subnormal) | 0 |
    | split of t0b | as split of t1 | < 2^-1010 |

  - Cascade. In a merge both children carry an absolute error; if each is at most E in norm the pair has
    sqrt(2) E, the merge is an isometry up to the factor 1 + c(n) < 1 + 2^-49, and one root product adds p.
    So A_0 = 0, A_k <= sqrt(2) (1 + 2^-49) A_(k-1) + p, and after at most ten levels
    A <= p sum_{j=0..9} sqrt(2)^j (1 + 2^-49)^j < 75 p = 75 * 2^-1011 < 2^-1004 (both children counted; an
    earlier count took one error per level).
  - Conclusion. Every contribution is below 2^-1004 against the allowance 2^-1000 (about 4 bits of room), and
    the counts depend only on N. Everything key-dependent (max|L10'|, the gains) multiplies the allowance inside the same interval
  recurrence that multiplies the rounding terms, so the final comparison with 2^-23 already includes it for
  whatever multipliers the key has. The stored tree is compared with the exact one directly, so underflow
  while building it is inside the measured differences.

| Key | Bound on \|mu' - mu\|, E-1 (upper endpoint) | Fraction of 2^-23 | Margin |
|---|---|---|---|
| 101 | 2^-27.307 | 0.0505 | 4.31 bits |
| 102 | 2^-27.520 | 0.0436 | 4.52 bits |
| 103 | 2^-27.229 | 0.0533 | 4.23 bits |
| 104 | 2^-27.297 | 0.0509 | 4.30 bits |
| 105 | 2^-28.148 | 0.0282 | 5.15 bits |
| 106 | 2^-27.028 | 0.0613 | 4.03 bits |

The figures agree with 3.9(e) to the digits shown: the directed rounding and the underflow term change
nothing visible. |mu'| is at most 2^15.4. Still assumed: binary64 round to nearest with CPython's
complex-product formula, the cited sqrt(5) u product bound, correctness of mpmath's interval arithmetic, and
the derivation in 3.9(b), (c), which has now been re-derived by one fresh AI reader (3.11i). That reader
argues the constants also hold under fused contraction (each component then has error at most 2u); neither
of us ran a contracting build, so I keep the exclusion.

**(c) Reference extractor (`extract/extract_e1.py`).** setup(key) builds the binary64 tree once with the
pinned code, runs C0, C1, C2 (`tree_cert.py`) and C3 (`centre_cert.py`) on that object, normalises it with
the pinned normalize_tree, checks the normalised leaves are bit for bit the widths C2 examined, and refuses
the key otherwise. extract(state, c): u in exact Python-integer arithmetic (revision 1, timed in the table below, used int64
with a magnitude check; see the paragraph after the table), t = fft(u)/q, the
recursion (the pinned ffsampling_fft operations in the same order, SamplerZ C-1), the 2,048 integers stored
directly as the coefficients of z0, z1 in the fixed call-order permutation, then s by the formula in (a)
with the divisibility asserted. Key 101, 256 identities, same machine and run as the comparison:

| | E-1/C-1 | Original extractor |
|---|---|---|
| Time per extraction (Python, one core) | 60.8 ms | 61.9 ms |
| of which: exact target, FFT, sampling, exact output | 1.7, 7.2, 48.3, 3.6 ms | |
| Preimage relation s1 + s2 h = c | 256 of 256 | |
| Second formula (c, 0) - (z + m) B, Python integers | identical on the 8 checked | |
| Python-integer path, same randomness (revision 2) | identical on the 2 checked | |
| Mean, max of the norm over sigma sqrt(2N) | 0.9985, 1.036 | 1.0000, 1.051 (512 identities, earlier run) |
| Stored half, Rice k = 11 | 1,823.1 bytes; pool 227.9 MiB | 1,823.8 bytes; pool 228.0 MiB |
| Largest \|z\| coefficient | 96 | |
| Setup including the certificate | 8.0 s | |

Revision 2 of the extractor (2026-12-11, after Ng): revision 1 formed q z in int64 before any magnitude check
and could refuse an extraction at the convolution guard. Now u, z, q z and the outputs are Python integers,
and each ring product chooses int64 convolution (only if N max|a| max|b| < 2^62) or Python-integer schoolbook
multiplication from the operand magnitudes before anything is narrowed or multiplied. No extraction is
refused, so the key law stays the one conditioned on C0 to C3. In the rerun all 1,536 products took the
int64 path; time per extraction 63.6 ms against 62.8 ms for the original in the same run; the table above
is the revision 1 run. Revision 3 (same day, after Ng): the product returns zero when either operand is
zero, before the path choice; previously a zero operand made the magnitude product zero, selected int64, and
the conversion of a large other operand raised OverflowError. The sheared key (F + 2^16 f, G + 2^16 g) is refused by setup. These are Python timings of one key and 256
identities; they show the revision costs about the same as the original here, not what a C implementation
would cost. The pool figure for E-1/C-1 is 227.9 MiB on this sample; the 228.0 MiB benchmark of 5a is still
the original extractor's.

**(d) Status.** For the E-1/C-1 extractor and a key passing C0 to C3: the SamplerZ inputs are in the box of
3.7(a) for every c and every reachable history (3.8d, 3.9, (b)), and the output is exact given the
integers. Open: randomised FFT-Klein equivalence (next), dNTRU^x for the key law conditioned on C0 to C3
(symbolic; setup refusals 0 of 104 fresh candidates, 3.9f), RLWE, the arithmetic assumptions of 3.7 and (b), and
all implementation questions (constant time, C port). 2^-123.75 stays conditional.

### 3.11 Exact recursion against the forward law: a pointwise ratio (added 2026-12-11; proposed by Ng, proof written and checked by me, no other reader)

This replaces row f of 3.4 and item 3 of 3.3. No statement about Klein's sampler on a re-indexed basis and no
smoothing parameter of the NTRU lattice is used.

Notation. Calls i = 1..2N in the pinned order (N = 1024). d_i: the exact leaf pivot serving call i (each
of the 1,024 leaves serves two calls). mu_i: the exact centre, a function of the target and of the integers
returned by calls before i. tau_i = sigma / sqrt(d_i). For a node with Gram matrix G (2 x 2, entries of FFT
length n) and a pair x: E_G(x) = (1/n) sum_j x_j G_j x_j^*.

**(a) Energy identity:** sum_i d_i (z_i - mu_i)^2 = ||(t - z) B||^2, for all real t and z.
1. Pointwise LDL. G = [[d00, d00 conj(l)], [l d00, |l|^2 d00 + d11]], so
   x G x^* = d00 |x0 + x1 l|^2 + d11 |x1|^2. With x = t - z: x0 + x1 l = t0 + (t1 - z1) l - z0 = t0b - z0.
   So E_G(t - z) = (1/n) sum d00 |t0b - z0|^2 + (1/n) sum d11 |t1 - z1|^2.
2. Split. For a real vector X of length n and y with split (y0, y1): put a = X_2i, b = X_2i+1, w the root,
   y_2i = y0 + w y1, y_2i+1 = y0 - w y1. Then a |y_2i|^2 + b |y_2i+1|^2
   = (a + b)(|y0|^2 + |y1|^2) + 2 (a - b) Re(y0 conj(w y1)) = 2 (y0, y1) [[X0, X1], [conj X1, X0]] (y0, y1)^*,
   with (X0, X1) = split(X) = ((a + b)/2, (a - b) conj(w) / 2). So (1/n) sum X |y|^2 = E_{G_X}(split y) with
   G_X the child Gram matrix the pinned ffldl_fft builds from X.
3. Bottom. At size 2, X has two equal real entries d, so G_X = diag(d, d): the two calls below have
   centres equal to the two (real) inputs, and E = d ((y0 - z)^2 + (y1 - z')^2).
4. Induction over the tree, applying 1 then 2 to each of the two terms (the first child is entered with
   t0b, which already contains z1, exactly as the centres mu_i of its calls do). At the root G = B B^* and
   Parseval gives E_G(t - z) = ||(t - z) B||^2.
With t = v/q (3.10a): (t - z) B = (c, 0) - z B = s. So sum_i d_i (z_i - mu_i)^2 = ||s||^2.

**(b) Product of pivots:** prod_i d_i = q^(2N), i.e. prod_i sqrt(d_i) = q^N.
Each mu_i is affine in (t, z_1..z_{i-1}), so with t = 0 the residual vector r = (z_i - mu_i)_i is r = z U
with U unit triangular in call order (the coefficient order of z differs from call order by a fixed
permutation, of determinant +-1). By (a) with t = 0, z B B^T z^T = r D r^T for all real z, D = diag(d_i).
Taking determinants, det(B)^2 = prod d_i. det B = q^N since B is a basis of
Lambda = {(x, y) in Z^2N : x + y h = 0 mod q}: its rows (g, -f), (G, -F) lie in Lambda (g = f h, and
G - F h = q / f = 0 mod q); the four blocks of B are commuting negacyclic matrices, so det B is the
norm of fG - gF = q, that is q^N, which is the index of Lambda in Z^2N.

**(c) The two laws.** Fix a certified key. For fixed c the map z -> s = (c, 0) - z B is a bijection from Z^2N
onto C_c = {s in Z^2N : s1 + s2 h = c}. Both laws are supported on exactly {(c, s) : s in C_c}: the ideal leaf
sampler has full support Z, and D_{Z^2N, sigma} has full support. Put
theta(mu, tau) = sum_{k in Z} exp(-(k - mu)^2 / (2 tau^2)) / (sqrt(2 pi) tau).
- Exact: c uniform on Z_q^N, z_i <- D_{Z, mu_i, tau_i} in order, s as above.
  P_exact(c, s) = q^-N prod_i exp(-(z_i - mu_i)^2 / (2 tau_i^2)) / (sqrt(2 pi) tau_i theta(mu_i, tau_i)).
  By (a) the exponentials multiply to exp(-||s||^2 / (2 sigma^2)); by (b) prod 1/tau_i = q^N / sigma^(2N). So
  P_exact(c, s) = exp(-||s||^2 / (2 sigma^2)) / ( (2 pi sigma^2)^N prod_i theta(mu_i, tau_i) ).
- Forward (E1 of 3.2): s <- D_{Z^2N, sigma}, c = s1 + s2 h.
  P_forward(c, s) = exp(-||s||^2 / (2 sigma^2)) / ( (2 pi sigma^2)^N theta(0, sigma)^(2N) ).
- Ratio, on the common support, with mu_i evaluated on the history z determined by (c, s):
      P_exact(c, s) / P_forward(c, s) = theta(0, sigma)^(2N) / prod_i theta(mu_i, tau_i).
  Both are probability laws (the first by construction, the second because c is a function of s), so no
  separate normalisation is involved. Direction: this is exact over forward, the one the reduction needs,
  R_a(P || forward) <= R_a(P || exact) * sup(exact / forward).
By the translation lemma (3.10a) the exact recursion run on the reduced target gives the same law of (c, s).

**(d) Bound.** Poisson summation: theta(mu, tau) = 1 + 2 sum_{k >= 1} exp(-2 pi^2 tau^2 k^2) cos(2 pi k mu), so
|theta - 1| <= eps(tau) := 2 x / (1 - x^3), x = exp(-2 pi^2 tau^2), decreasing in tau. C2 gives a binary64
width >= SIGMIN within 2^-24 relative of tau_i, so tau_i >= SIGMIN / (1 + 2^-24) = 1.29828026 and
eps <= 7.1055 * 10^-15 (Ng: 7.106 * 10^-15; a direct sum over the integers at 65 centres gives the same
maximum). theta(0, sigma) - 1 <= 2 x / (1 - x^3) with x = exp(-2 pi^2 sigma^2) (the first term 2x alone is a lower
bound; corrected 2026-12-11 after Ng), below 10^-(10^8); the script keeps it with log1p.
      -1.4552 * 10^-11 <= ln( P_exact / P_forward ) <= -2N ln(1 - eps) + 2N ln theta(0, sigma) <= 1.4552 * 10^-11
per extraction, for every (c, s). Pool of 131,068: at most 1.9073 * 10^-6 (rounded up) = 2^-19.0. Ng's 3.815 * 10^-6 is twice
this (it allows eps for theta(0, sigma) as well) and is also a valid bound.

**(e) Projection and composition with 3.7.** Let P_C be the law of (c, s) output by the E-1/C-1 extractor on
a key passing C0 to C3, c uniform.
1. Given c, the code's integers are 2,048 sequential SamplerZ calls whose inputs lie in the box of 3.7(a)
   relative to (mu_i, tau_i) on the same preceding integers, for every history the code can reach (C2, C3).
   The Renyi chain rule with the supremum over those histories gives
   R_513(P_C(z | c) || exact(z | c)) <= exp(2048 * 4.757092411243042 * 10^-12) (the full endpoint of 3.7; the
   short literal 4.758 * 10^-12 would give a pool total of 1.279085 * 10^-3, not the figure below); averaging over the common uniform c does not
   exceed the supremum.
2. s is the same function of (c, z) in the code (exact integer formula) and in the exact recursion on the
   reduced target, so by data processing the bound holds for the laws of (c, s).
3. Multiply by the pointwise bound of (d): ln R_513(P_C || forward) <= 2048 * 4.757092411243042 * 10^-12 + 1.455198 * 10^-11
   per extraction.
4. The reduction reveals (Hid(i), s2_i) = (c, s2). Projection is a function applied to both laws, so the
   same bound holds for the revealed pair (s1 is not a function of (c, s2) over the integers, only modulo
   q; data processing does not need it to be).
5. Pool. Given (h, B) the N_slots - 4 extractions are independent in both laws, so the bounds multiply:

| Term | Pool ln R_513 | Share of 2^-8 |
|---|---|---|
| C-1 sampler on certified inputs (3.7; `cert_c1_128_128_16.json` gives 0.001276933300545133) | <= 1.276934 * 10^-3 | 32.69% |
| Exact recursion against the forward law (this section) | <= 1.9073 * 10^-6 | 0.05% |
| Total, rho_513^(N_slots - 4) <= exp(1.278841 * 10^-3) | <= 1.278841 * 10^-3 = 2^-9.61 | 32.74% |

Figures after <= are rounded up (the earlier 1.27884 * 10^-3 was rounded down; corrected 2026-12-11 after Ng).
So the factor on the inner bracket of the Renyi form (3.2) is at most 1.00128 (1.0012797).

**(f) Checks (`extract/exact_ratio.py`, key 101, three identities, 300-bit replay of the exact recursion on the
integers of an E-1/C-1 run).** Identity (a): relative difference below 2^-290. Identity (b): sum ln d_i equals
2N ln q to 2^-282. Changing the integer of call j (five values of j) leaves every centre of calls up to j
unchanged. Path log ratios: 2.3 * 10^-15, -4.1 * 10^-15, -1.8 * 10^-14, inside +-1.4552 * 10^-11 (the bound of (d),
1.455197 * 10^-11; not the per-call target 1.455236 * 10^-11 of 3.7(e), a different quantity). The values are
from the one archived run; a fresh run draws different integers. These check the
conventions on three paths; the statement rests on the proof in (a) to (c).

**(g) What this settles and what it rests on.** For the E-1/C-1 extractor and keys passing C0 to C3, the
sampler factor of the Renyi form is bounded with every step either proved here or certified by a checker:
no step is left as "equivalence to Klein". It rests on: the per-call certificate of 3.7 (finite grid, own
interval code, IEEE-correct binary64, one-ulp pow); the per-key checks C0, C2 and C3 (mpmath intervals, the
rounding model of 3.9a, my derivation of 3.9b,c; C1 is not used by the pool bound and only shapes the key
law); and the proofs of 3.10(a) and of this section, which have
had no reader other than Ng's statement of the identities and numerical check of one path. Still symbolic:
dNTRU^x for the key law conditioned on C0 to C3, and five-sample RLWE. At the reviewed tag no code sampled the conditioned law; since then the generator is specified as
`extract_e1.keygen_certified` (3.9f): an output X of `extract_bench.keygen` conditioned on `setup` returning.
"Admitted" in the pool bound means X is an output of `keygen` and setup returns on it, on a platform
satisfying the rounding model.

**(h) Fresh-reader review (2026-12-11).** A separate AI session with no prior context reviewed tag
`ibe-burn-review-r1` against `REVIEW_BRIEF_IBE_R1.md`. Verdict: the claim holds after a stated narrowing
(conditional on the stated assumptions; "admits" as above; the total needs the full per-call endpoint).
No error in the reasoning and no code/analysis mismatch found. Least-checked link: the constants of the C3
derivation (3.9b,c), read for structure only; margin a factor of 16 or more on the six keys. Report:
`REVIEW_IBE_R1_fresh_reader.md`. The corrections above (endpoint in (e), C0/C2/C3 in (g), stale int64
sentence in 3.10(c), generator wording) were made after the tag. This is an AI review, not a human one. 2^-123.75 remains the value for an
illustrative inner probability of 2^-128; with the factor 1.00128 included that contribution is 2^-123.75644 with the ordering of 3.2 adopted on 2026-12-13 (16 inside the exponent), and was 2^-123.74865 with the earlier ordering, before the additive abort terms.

What the inequalities are conditional on:
1. A value for eps_samp (SD form) or rho_a (Renyi form) for the code actually run: see above.
2. dNTRU^x for the key distribution at q about 2^23, and ring-LWE with five samples, secret and errors chi.
3. Classical random oracles; atomic durable erasure; single challenge; S* enters only through Hs programming.
4. The argument has had no reader other than its author and the AI review that prompted this revision.

Decoding failures again do not enter the bound. That matters more here than for ML-KEM: published attacks use
decryption failures of NTRU-type schemes to recover keys, and here each user key answers at most one query.

**(i) Second fresh-reader review: the constants behind C3 (2026-12-11).** A separate AI session with no prior
context reviewed tag `ibe-burn-review-r2` against `REVIEW_BRIEF_IBE_R2.md`; report
`REVIEW_IBE_R2_C3_fresh_reader.md`, its checker `extract/review_r2_indep.py`. This is an AI review, not a
human one. Verdict: C3 == True implies |mu' - mu| <= 2^-23 and |mu'| < 2^52 at every call, under the stated
rounding model. The reader derived the split, merge, cascade and node-step bounds from the pinned source
before reading 3.9(c), found the same terms as `centre_cert.bound` with no missing first-order term and no
larger constant, and reproduced the six archived bounds to 11 digits with an implementation of its own.
Findings, each checked by me against the source and accepted:
- Error: the underflow sentence of 3.10(b) (2^-1073 "beyond the sqrt(5) u bound") was unsupported. Corrected
  there to 2^-1011 per product; the 2^-1000 allowance still covers it, no number changes.
- Error: "all magnitudes below 2^52" in 3.9(e); `maxabs` is a norm. Text corrected; the predicate is
  unchanged, so the key law and the 104-candidate measurement are unchanged.
- Presentation: what c(n) is relative to, the role of the 1 + 2^-40 factor, why rho(2) = 0, gains for
  complex error vectors, trace bound at the root. Added to 3.9(a), (b).
- Not derived by the reader: the sqrt(5) u product bound, taken from the literature. With (1 + sqrt 2) u,
  which the reader proves, all six keys still pass and the bounds move by at most 0.017 bits.
- Not checked by the reader: 3.9(d), mpmath intervals, libm hypot, C0 to C2 beyond a point comparison, the
  104 fresh candidates, any other platform.

## 4. Parameters (heuristic; reproduce with `python3 params.py` and `python3 scan.py`)
Sampler width as in Falcon, sigma = 1.17 sqrt(q) * eta; my formula gives 210 for Falcon-512 against the
specified 165.7 (I used a smaller smoothing epsilon), so it overstates noise and key size by about a quarter. Anchors for the hardness formula:
ML-KEM-768 block size 624 (published about 625); Falcon-512 forgery 384 (specification 411), key recovery 484
(specification 458). Treat every figure as plus or minus 10%.

N = 1024, q about 2^23, smallest ciphertext with per-slot failure below 2^-30:
(The failure column below is the original Gaussian approximation at the wider design width; section 4b replaces it with bounds at the adopted width: 2^-27.5, 2^-51.2, 2^-39.6 proved for the three rows.)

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

## 4a. Standard-estimator comparison of the three ring-LWE rows (2026-12-11)
Tool: malb/lattice-estimator at commit 67e4e7d, `LWE.estimate` with its default cost models, run in the
`sagemath/sagemath:latest` container. Script `rlwe_estimate.sage`, raw output `rlwe_estimate_67e4e7d.txt`.
Model: plain LWE with n = 1024, q = 8,380,417, secret and error both from chi; the ring structure is ignored.
The parameter object was built with m = 1024 and with m = 5120 (five ring samples), and the default
`LWE.estimate` was run on each. What the two runs returned: the same usvp, bdd and dual-hybrid lines; a
different BKW cost (above 2^234 in both); and, for the third row, a different m chosen by the plain dual attack
(1024 against 1062). This is not a sensitivity result for dual-hybrid: at this commit its optimiser calls
`cost` without the sample count (`lwe_dual.py` line 676), and `cost` then sets m = params.n = 1024 (line 589),
so both runs used m = 1024 there, as the reported "m: 1024" shows. A statement about dual-hybrid with more
samples would need the count passed explicitly and varied; that was not done here. (Done 2026-12-13 in 4d: with m
passed explicitly the dual-hybrid optimum is at m between 896 and 1024, within 0.2 bits of the figures below.)

"Block size" is the estimator's beta; core-SVP bits are 0.292 beta and 0.265 beta computed from it; "rop" is
the estimator's own operation count (log2), which includes its sieving-cost model and is not core-SVP.

| chi | section 4 (simplified primal) | usvp beta, rop | bdd beta, rop | dual-hybrid beta, rop | smallest beta: classical / quantum core-SVP |
|---|---|---|---|---|---|
| uniform {-1,0,1} | 388, 113 / 103 | 387, 139.9 | 378, 137.9 | 372, 137.0 | 372: 108.6 / 98.6 |
| centred binomial, variance 1 | 400, 117 / 106 | 400, 143.5 | 391, 141.6 | 387, 141.0 | 387: 113.0 / 102.6 |
| centred binomial, variance 2 | 424, 124 / 112 | 424, 150.2 | 415, 148.0 | 414, 148.5 | 414: 120.9 / 109.7 |

Reading:
- The simplified primal formula of `params.py` agrees with the estimator's usvp block size to within 1.
- It is not the cheapest attack the estimator reports. bdd lowers the block size by 9, and dual-hybrid by 10
  to 16, so the core-SVP figures of section 4 are 3 to 4.4 bits optimistic against this estimator.
- Smallest block size and lowest reported operation count are two rankings and they differ on the third
  row: dual-hybrid has the smallest beta (414) but bdd has the lower rop (2^148.0 against 2^148.5). On the
  first two rows dual-hybrid is lowest in both (2^137.0, 2^141.0). The last column of the table ranks by beta
  only; its core-SVP figures (for example 120.9) are a block-size proxy, not the estimator's cost.
- The dual-hybrid cost model is contested in the literature; the bdd figures (110.4, 114.2, 121.2 classical)
  do not depend on it.
- These are heuristic estimator outputs for plain LWE. They are not a proof, they do not cover attacks that
  use the ring, and the five-sample ring-LWE assumption of section 3 stays symbolic.

## 4b. Honest decoding failure, as bounds (2026-12-11; row A proposed by Ng, checked and extended by me; no other reader)

Scripts: `fail/fail_bound.py` (bounds, `fail_bound.json`), `fail/fail_check.py` (algebra on key 101,
`fail_check_seed101.json`). Sampler width as adopted: sigma = SIGMIN * 1.17 sqrt(q) = 4397.3 (the "per-slot
failure" column of section 4 used the wider design value and a Gaussian approximation; it is superseded by
this section). "Honest" means: r, e1, e2, m are fresh coins of a sender following Enc, independent of the
keys and oracles. Nothing here covers maliciously formed ciphertexts.

**(a) What the decoder sees.** With y = r h + e1, u' = Decompress(Compress(y, du)) = y + delta_u, and the same
for v with delta_v: for a slot with user key (s1, s2), s1 + s2 h = Hid(i) mod q,

    v' - trunc(s2 u') = Encode(m) + trunc(X) + e2 + delta_v  (mod q),   X = r s1 - (e1 + delta_u) s2 over the integers.

Checked exactly on 48 encryptions per row with E-1/C-1 keys of seed 101 (12 identities): identity holds in
all, 0 bit errors, rms of a coefficient of X 197,959 / 189,654 / 331,195 for rows A / B / C.

**(b) Thresholds (exhaustive over all 8,380,417 residues, exact integers).**
- Compress/Decompress as in `extract_bench.py`. du = 23: the round trip is the identity. du = 22: |delta_u| <= 1.
  du = 21: |delta_u| <= 2. dv = 4: |delta_v| <= 261,888. dv = 3: |delta_v| <= 523,776 (circular).
- rep = 1, the benchmark decoder ((w + floor(q/4)) mod q) div ((q+1)/2): returns m for both m whenever the
  noise n satisfies |n| <= 2,095,103. With |e2| <= 2 (row A): a wrong bit implies |X_k| > T = 1,833,213.
  Ng's T = 1,833,212 is the same up to the strictness of the inequality (confirmed). Row B (|e2| <= 1): 1,833,214.
- rep = 4 (row C). The repetition decoder was never specified; I specify it here: bit b is carried by
  coefficients b + 256 t, t = 0..3; with y_t = min(w_t, q - w_t), output 1 iff y_0 + y_1 + y_2 + y_3 >= q - 1.
  For m = 0, y_t <= |n_t|; for m = 1, y_t >= (q-1)/2 - |n_t|. A wrong bit implies sum_t |n_t| >= q - 1, hence
  sum_t |X_t| >= T4 = q - 1 - 4 (4 + 523,776) = 6,285,296. This rule is not a maximum-likelihood decoder (an
  earlier version of this line said so; corrected 2026-12-12 after the review recorded in 4c(d)): four received
  residues 2,095,104 decode to 1 although each is nearer to Encode(0) (distance 2,095,104 against 2,095,105).
  The minimum-summed-circular-distance rule is not a threshold on sum_t y_t at all (corrected after the tag
  ibe-burn-review-r3, where this line said "threshold q + 1"; Ng and Astra 6.3 found that wrong for odd q):
  the distance of w to Encode(1) is (q+1)/2 - y if 1 <= w <= (q-1)/2 and (q-1)/2 - y if w >= (q+1)/2 or w = 0,
  so that rule outputs 1 iff sum_t y_t > q + 1 - (k + z)/2 with k the number of the four residues in
  [(q+1)/2, q) and z the number equal to 0. (Corrected again 2026-12-13: the version at commit 8996803 had no z
  and was wrong at w = 0, the only residue where its per-residue formula fails; found by Astra 6.3, checked
  over all q residues and on 2,000,000 four-tuples in `fail/mindist_check.py`. Residues 0, 2793472, 2793473,
  2793473 have distance sums 8,380,418 to Encode(0) and 8,380,417 to Encode(1), so minimum distance gives 1,
  and the formula without z gives 0.) Example:
  residues 4541697, 77216, 7878154, 4418199 have sum_t y_t = q and k = 3; minimum distance gives 1, a
  threshold q + 1 gives 0. Neither rule is maximum likelihood for Gaussian noise. Only the implication "wrong bit => sum_t |X_t| >= T4" is used. Implemented in `fail_check.py` and
  `fail_regress.py`.

**(c) Forward-law bound for one slot.** Under the forward law of 3.11 the 2,048 coefficients of (s1, s2) are
independent centred discrete Gaussians of width sigma, independent of (h, r, e1), hence of delta_u.
- For centred D_{Z,sigma}: E exp(t s) = exp(t^2 sigma^2 / 2) rho(Z - t sigma^2) / rho(Z) <= exp(t^2 sigma^2 / 2).
- Row A, one coefficient: X_k = sum_j +- r_j s1_(k-j) - sum_j +- e1_j s2_(k-j); the 2,048 products use
  2,048 distinct coefficients of s and 2,048 distinct coefficients of (r, e1), so they are independent.
  With a = sigma^2 lambda^2 / 2 and chi^2 in {0, 1, 4} with probabilities 6/16, 8/16, 2/16,
  P(some of 256 bits wrong) <= 512 exp(-lambda T) ((6 + 8 e^a + 2 e^(4a)) / 16)^2048. Ng's formula; confirmed.
- Compressed u (rows B, C). Given r (and h), t_j = (r h)_j is fixed and the coordinates e1_j + delta_u(t_j + e1_j)
  are independent, with a law that depends on t_j. Without an assumption on r h, I take the maximum over
  t in Z_q of E_e exp(a (e + delta_u(t + e))^2), computed over all residues.
- rep = 4. sum_t |X_t| >= T4 implies sum_t eps_t X_t >= T4 for one of 16 sign patterns. sum_t eps_t X_(b+256t)
  is the coefficient b of (E r) s1 - (E (e1 + delta_u)) s2 with E = sum_t eps_t y^-t, y = x^256. Writing
  r = sum_(c<256) x^c rho_c(y), ||E r||^2 = sum_c ||E rho_c||^2 in Z[y]/(y^4+1), and the 256 blocks rho_c are
  independent. So the bound is 256 * 16 * exp(-lambda T4) * max_eps (M_r(eps) M_e(eps))^256, with
  M_r = E exp(a ||E rho||^2) over rho in chi^4 (exact enumeration) and M_e the maximum of the same expectation
  over all 4-tuples of the 21 laws that e + delta_u(t + e) takes as t ranges over Z_q (194,481 tuples, exact).
- k slots at once. Given (r, e1, h) the keys of distinct slots are independent in the forward law, and the
  bound for one slot is C exp(-lambda T) exp(a V) with V a function of (r, e1, h) only. So
  P(k given slots all fail) <= C^k exp(-k lambda T) E exp(k a V): the same formula with a replaced by k a.
  This is how the shared coins r, e1 are accounted for; the result is not the k-th power of the one-slot bound.
  For rep = 4 the one-slot conditional bound is 256 exp(-lambda T4) sum_eps f_eps with f_eps = exp(a V_eps), and V_eps
  differs between the 16 sign patterns. The step used (stated here after the review in 4c(d); the code already
  computed this) is the power-mean inequality ((1/16) sum_eps f_eps)^k <= (1/16) sum_eps f_eps^k, which gives
  (256 * 16)^k exp(-k lambda T4) max_eps E exp(k a V_eps).
- lambda is optimised numerically; any lambda gives a valid bound.

**(d) Transfer to E-1/C-1 keys, and the hashed slot.**
- One fixed slot, fixed coins: the failure event is a function of (c, s) of that identity. By 3.11(e) steps 2, 3,
  for every admitted key, P_real(E) <= (P_forward(E) R)^(512/513), ln R <= 2048 * 4.757092411243042e-12 +
  1.455198e-11 = 9.7571e-9. Averaging over the coins keeps the bound (x -> x^(512/513) is concave). k distinct
  identities: R^k, the extractions being independent given (h, B) in both laws.
- Slot chosen by Hs(u, H(h)): for fixed coins and fixed oracle Hs the four slots are fixed and distinct, and
  the keys do not depend on Hs or the coins; the bound for fixed slots holds for each value, hence on average.
- Live slots (wording narrowed 2026-12-12, 4c(d)). Earlier ciphertexts only erase keys. For any fixed j,
  {slot S_j is live and fails} is inside {slot S_j fails}. What follows is a bound on joint events, not on
  conditional probabilities:
      P(all four slots are live and all four fail) <= p_4,
      P(at least one slot is live and every live slot fails) <= 4 p_1.
  Neither is a bound conditional on a survival event; given a survival event of probability P_live the
  conditional probability is at most 4 p_1 / P_live, and nothing here bounds P_live from below when an
  adversary chooses the history.
- Scope: probabilities are over the uniform targets Hid(i), the extraction coins of the slot's key and the
  sender's coins (the forward law of 3.11 is a law of the pair (c, s)). Not conditional on a realised pool, on
  earlier failures or on an adversarial survival history (see 4c(a)).
- Conditional on what 3.11 is conditional on (certificates of 3.7 to 3.10, arithmetic assumptions), and on chi
  being sampled exactly.

**(e) Results (log2 of the upper bound on the probability that at least one of the 256 bits is wrong).**

| Row | chi, rep, du, dv | Ciphertext | One slot, forward | One slot, E-1/C-1 | All four slots, E-1/C-1 | One slot if r h is treated as uniform (heuristic) |
|---|---|---|---|---|---|---|
| A | binomial variance 1, 1, 23, 4 | 3,488 B | -51.308 | -51.207 | -195.59 | same as bound (no compression of u) |
| B | uniform {-1,0,1}, 1, 22, 4 | 3,360 B | -27.577 | -27.523 | -108.40 | -56.9 |
| C | binomial variance 2, 4, 21, 3 | 4,256 B | -39.669 | -39.591 | -145.91 | -51.4 |

- Row A. Ng's lambda = 1/22000 gives -51.3000 forward and -51.2000 after transfer (his -51.29997 and "below
  -51.19" confirmed; the difference is T + 1). Optimal lambda (1/22247): the table. Conditioning on (r, e1)
  and using the exact law of V = ||r||^2 + ||e1||^2 (convolution) gives -51.349 forward, -51.249 after transfer.
  Two and three slots: -100.75 and -148.83.
- Row B is the finding. The proved bound is only 2^-27.5 for one slot, above the 2^-30 target of section 4.
  Cause: at du = 22 the step is 1.998, and for 0.098% of residues t the rounding error is aligned with e1
  (e + delta_u in {-2, 0, 2}, second moment 8/3 against 1 to 4/3 for the other residues). The bound must
  assume every coordinate is of that kind, because nothing proved says r h avoids those residues. If the
  coordinates of r h are treated as independent uniform residues the figure is 2^-56.9, but that is a
  pseudo-randomness heuristic about r h, not a bound. Row C has the same gap (12 bits).
- So with what is proved, row A has a smaller failure bound than the smaller row B, and row C's repetition
  code does not buy a better proved bound than row A.
- A possible repair, not adopted: the sender knows delta_u and could redraw (r, e1) when ||e1 + delta_u||^2
  exceeds a published cap. That changes Enc and the ring-LWE distribution and would need its own analysis.

Not done: no simulation of the tail (it is out of reach); no bound for malicious ciphertexts; chi sampling
and Compress in an implementation other than the benchmark's formulas; float64 evaluation of the final sums
(positive terms, no cancellation; not interval-checked).

## 4c. Second reading of the reliability bounds, a sharper tail, and a lower-endpoint Decompress (2026-12-12)

An AI review (Astra 6.3, of commit ca69407, written without seeing 4b) is archived as
`REVIEW_IBE_R3_reliability_astra63.md`. Its three files (reliability.md, .py, .txt) were sandbox links and were
not available to me, so what follows is my own derivation of each of its claims (`fail/fail_mills.py`,
`fail_mills.json`), not a check of its proofs. Neither it nor this section is a human review.

**(a) Agreement.** Independence in one coefficient; honest slot hash; row A (-51.2998 forward, -51.1998 after
transfer at lambda = 1/22000 with T = 1,833,212 and sigma rounded up; mine -51.3000 / -51.2000 with T + 1);
conditioning on r to make the coordinates of e1 + delta_u independent, with the worst residue per coordinate;
the 16 sign patterns for rep = 4 (its -39.5, mine -39.59); no fourth power for the four slots (4b(c) uses
a -> k a). Scope, which the review states and 4b(d) left implicit: every figure is a probability over the
extraction coins of the slot's key as well as the sender's coins. It is not a bound conditional on a realised
pool, on earlier decoding failures, or on an adversarial survival history.

**(b) Sharper tail (the review's "Gaussian comparison with a Mills bound"; my derivation).** s ~ D_{Z,sigma}^n,
a in Z^n, C = [-1/2, 1/2]^n.
- Jensen on the cube: int_C rho(k + u) du >= rho(k) exp(-n / (24 sigma^2)), since E u = 0, E |u|^2 = n/12.
- Poisson: rho(Z) >= sigma sqrt(2 pi).
- So P(a.s > T) <= exp(n / (24 sigma^2)) P(a.Y > T'), Y ~ N(0, sigma^2 I), T' = T - |a|_1 / 2, and with
  Q(x) <= phi(x) / x:  P(a.s > T) <= e^(n/(24 sigma^2)) (sigma |a|_2 / (T' sqrt(2 pi))) exp(-T'^2 / (2 sigma^2 |a|_2^2)).
- Then exp(-T'^2 / (2 sigma^2 V)) <= exp(-lambda T' + lambda^2 sigma^2 V / 2), and sqrt(V) e^(aV) <= e^((a+b)V) / sqrt(2 e b)
  for any b > 0; the expectation over (r, e1) is bounded as in 4b(c). |a|_1 is replaced by its maximum
  (N (max|r| + max|e1 + delta_u|), times 4 for rep = 4). n = 2048: the Jensen factor is e^(4.4e-6).
This gains 3.87 to 4.37 bits over Chernoff, depending on the row (an earlier version said 4.0 to 4.4 on every row;
three of the rows added later gain 3.87 to 3.96).

**(c) Lower-endpoint Decompress (proposed by the review for variance 1; I also ran it on the other rows).**
Compress is unchanged. D_low(j) = ceil((2j - 1) q / 2^(du+1)) mod q. Checked over all residues for du = 22, 21:
it is the (circularly) least element of bin j, so delta_u in {-1, 0} at du = 22. The ciphertext is the same
string as before; only the receiver's reconstruction differs.

| chi, rep, du, dv, Decompress(u) | Ciphertext | Worst / mean second moment of e1 + delta_u | One slot, E-1/C-1, Chernoff | One slot, E-1/C-1, Gaussian tail | eps_u per coordinate (3.2, G2) |
|---|---|---|---|---|---|
| variance 1, 1, 23, 4 (row A) | 3,488 B | 1 / 1 | -51.207 | -55.573 | 6/16 |
| ternary, 1, 22, 4, nearest (row B) | 3,360 B | 8/3 / 1.166 | -27.523 | -31.608 | 2/3 |
| ternary, 1, 22, 4, low | 3,360 B | 5/3 / 1.166 | -42.873 | -47.181 | 2/3 |
| variance 1, 1, 22, 4, nearest | 3,360 B | 5/2 / 1.500 | -25.756 | -29.766 | 10/16 |
| variance 1, 1, 22, 4, low | 3,360 B | 27/16 / 1.500 | -35.957 | -40.122 | 10/16 |
| variance 2, 4, 21, 3, nearest (row C) | 4,256 B | - | -39.591 | -43.620 | 210/256 |
| variance 2, 4, 21, 3, low | 4,256 B | - | -25.305 | -29.188 | 210/256 |

- The review's figures are reproduced: 5/2 -> 27/16; below 2^-35.9 (Chernoff); below 2^-31.29 for row B (mine
  -31.61 with the tail of (b)); (10/16)^1024 <= 2^-694.3 for eps_u (it is 2^-694.35; the review and an earlier version of this line wrote 2^-694.4), which is the existing formula of 3.2 evaluated
  at variance 1, du = 22 (Compress is unchanged, so the formula is too).
- Not in the review: the same rule on the ternary row gives a bound below 2^-47.18 at 3,360 bytes, better than variance 1
  at that size; and it is harmful at du = 21 (bins of 4: the nearest rule is the right one there).
- Why it works at du = 22: bins have 2 elements, except 8,191 singleton bins (0.1953% of the
  2^22 symbols, holding 0.09774% of the residues; an earlier version gave the second figure for the first). With the nearest rule the error is
  +-1 on some residues and can add to e1; with the low rule delta_u is in {-1, 0} and the worst alignment is milder.
- Security argument, my reading only: Decompress enters 3.0 to 3.2 solely through the deterministic slot
  decryption Decode(v_j - trunc(u s2_i)); the ring-LWE samples, Hs, Hc and the tag are functions of the
  transmitted symbols. (An earlier version listed a "re-encryption check" here. IB-BP has none; that was my error.)
  Step by step in 3.2: G1 needs slot decoding to be deterministic and compares tags; G2 and eps_u use the
  transmitted u; the uses and G3 concern the bits "decoded message equals the reference message", whatever
  Decode is; E1 to E3 (E0 to E3 before the reordering of 3.2) build Body with Compress only. No term depends on Decompress or on dv. The review in
  4c(d) reached the same conclusion; both are AI readings.
- Lattice-estimator rows of 4a are unaffected (same chi, same n, q).

**(d) Review of 699beb7 (Astra 6.3, archived as `REVIEW_IBE_R4_reliability_astra63_699beb7.md`).** It reports
reproducing all seven rows of (c) with its own upward-rounded checker; its files were again sandbox links, so I
have not seen that checker and cannot confirm what it does. Its findings, each checked by me against the text:
- Repetition decoder called maximum likelihood: wrong, counterexample confirmed. Corrected in 4b(b).
- Shared coins for rep = 4: power-mean step missing from the text. Added to 4b(c); the code and numbers are unchanged
  (four-slot Chernoff exponent -145.917 as before).
- Live-slot statement read as conditional: narrowed in 4b(d); Hid targets added to the scope.
- "Re-encryption check": IB-BP has none. Corrected in (c).
- 2^-47.2 should be the strict "below 2^-47.18"; singleton bins are 0.1953% of symbols, 0.09774% of residues.
  Both corrected in (c).
- Two further rep = 1 configurations, which I computed with `fail_mills.py` before comparing (T = 1,571,325 and
  1,571,326, from |delta_v| <= 523,776 at dv = 3):

| chi, du, dv, Decompress(u) | Ciphertext | One slot, E-1/C-1, Chernoff | One slot, E-1/C-1, Gaussian tail | Four slots, Gaussian tail | Review | eps_u per coordinate |
|---|---|---|---|---|---|---|
| variance 1, 23, 3, exact | 3,360 B | -35.409 | -39.576 | -152.91 | below -39.57 | 6/16 |
| ternary, 22, 3, low | 3,232 B | -29.213 | -33.314 | -130.11 | below -33.31 | 2/3 |
| ternary, 22, 3, nearest | 3,232 B | -17.867 | -21.740 | -85.97 | not given | 2/3 |
| variance 1, 22, 3, low | 3,232 B | -24.135 | -28.098 | -109.09 | not given | 10/16 |

  Sizes: u is 1024 du bits, each of the four v_j is 256 dv bits, tag 32 bytes; dv = 4 -> 3 saves 4 * 32 = 128 bytes.
  The variance-1, du = 23, dv = 3 row keeps exact u, the reference chi, and eps_u = (6/16)^1024 unchanged; its bound
  is 0.55 bits weaker than variance 1 with du = 22 and the low rule. dv enters no term of 3.2.

**(e) Decoder regression on E-1/C-1 keys (`fail/fail_regress.py`, `fail_regress.json`; mine, written without the
review's implementation).** Keys 101 and 102 (`setup` returns on both), falcon.py 5145a81. For eight rows (A, B,
ternary low, variance 1 du 22 nearest and low, variance 1 dv 3, ternary du 22 dv 3 low, C): sender coins, four
distinct slots from a hash of the packed u, shared r and e1, bit-packed body, unpack, Decompress by the row's rule,
slot decryption with the extracted s2, Decode.

| Check | Result |
|---|---|
| Bodies / slot decodes / bits | 112 / 448 / 114,688 |
| Packed length + 32 = table size; unpack(pack) = identity | all |
| Compress(Decompress(Compress(y))) = Compress(y), all residues, du 23/22/21 both rules, dv 4/3 | all |
| w = Encode(m) + X + e2 + delta_v, X over the integers | 0 mismatches |
| Bit errors | 0 |

The review reports the same outcome on its own test (2 keys, 112 bodies, 768 slot decodes, 0 errors). This is a
regression on honest ciphertexts. It is not the authenticated KEM (no Hc, G, tag or erasure), and it says nothing about the
tail: the largest |X| is 0.94e6 on the rep = 1 rows against T of 1.57e6 to 1.83e6, and 1.40e6 per coefficient on
row C, whose threshold is 6.29e6 on a sum of four.

Status: the reference row stays row A (3,488 B); no parameter is adopted. Candidates at 3,360 B: variance 1 with
dv = 3 (the review's preference: nothing but dv changes), variance 1 or ternary with du = 22 and the low rule.
At 3,232 B: ternary, du = 22, dv = 3, low rule. Ternary has the smaller estimator figures in 4a (108.6 against
113.0 classical). Not done: float64 final sums; no human review. Readers of 4b and 4c: the two Astra readings (checkers not seen
by me) and the fresh reader of (f).

**(f) Fresh reader of tag `ibe-burn-review-r3` (e017a7e; an AI reader in a separate session; report
`REVIEW_IBE_R5_reliability_fresh_reader.md`, its scripts and outputs in `fail/review_r5/`).** The brief
(`REVIEW_BRIEF_IBE_R3.md`) gave no earlier conclusion or number and asked for an independent derivation before
4b(e), 4c, the reviews or any archived output were opened. The reader reports freezing its code and numbers
(hashes in `PART1_FROZEN_AT.txt`) before opening them, with two disclosed exceptions: its prose was written
afterwards, and its reading of 3.0 to 3.2 came after it had seen the conclusion of (c), so that item is a check
and not an independent derivation.
- Verdict: no wrong or unsupported inequality in 4b(a) to (d) or in the comparison lemma of (b). Every printed
  number reproduced, by a rerun of the scripts in a clean directory and by its own code that does not import them.
- Its own route (exact law of V, a local-limit bound on the lattice orthogonal to b, a shift by max |b_i|) gives,
  one slot / four slots after transfer: A -55.77 / -213.59, B -31.71 / -125.08, ternary low -47.32 / -183.69,
  variance 1 du 22 nearest -29.91 / -117.63, variance 1 du 22 low -39.38 / -153.07, variance 1 dv 3
  -39.75 / -153.56, ternary dv 3 low -33.44 / -130.59, C -42.28 / -158.64. Within 0.2 bits of (c), (d) on six
  rows (slightly stronger); 0.74 and 1.34 bits weaker on the variance-1 low row and on row C, where its
  worst-case reduction is lossier. I have read that derivation and not re-proved it; the tables of this document
  are unchanged and remain the ones produced by `fail_bound.py` and `fail_mills.py`.
- Errors found, both confirmed by me and corrected after the tag: the "threshold q + 1" sentence of 4b(b)
  (also found by Ng and Astra 6.3; its form q - 1 + L/2, L the number of residues in the lower half, is my
  q + 1 - k/2 with k = 4 - L); and "4.0 to 4.4 bits on every row" in (b) (three rows gain 3.87 to 3.96).
- Rounding: thirteen printed exponents were rounded to nearest and so were stronger than computed, by at most
  0.005 bits. They are now truncated towards zero (-51.349 in 4b(e); twelve entries in the tables of (c), (d)).
  (10/16)^1024 is 2^-694.35, now written as <= 2^-694.3. The row C Chernoff figure is -39.591 in both places.
- Code remarks, confirmed: `fail_mills.py` gives no four-slot Gaussian-tail figure for rep = 4 (none is printed
  here; the reader's own code gives -161.79); extraction in `fail_check.py` and `fail_regress.py` draws from
  `os.urandom`, so the rms and largest-|X| values are not reproducible to the digit, only the identity and the
  zero error counts are; `fail_regress.py` selects slots from a hash of the packed u alone, not Hs(u, H(h));
  `fail_mills.py` used sigma (1 + 1e-12) in the Jensen factor, where rounding up goes the wrong way (relative
  effect 1e-18; now the unrounded sigma is used there); the maximum over sign patterns is redundant for the
  nearest rule and needed for the low rule at du = 21.
- Further points I accept: the bounds hold for every m, not only a fresh one (the thresholds do not depend on
  m); the hashed-slot step needs Hs independent of Hid and of the extraction coins, which holds in the
  random-oracle model; the live-slot bounds are per honest ciphertext, so an adversary choosing among n honest
  ciphertexts costs a factor n; nothing bounds the probability that no slot is live; 4c(a) listed the review's
  -39.5 for row C as agreement although that review's decoder minimises summed distances, and the same bound
  covers both rules because either fails only if sum_t |n_t| >= q - 1.
- Still open: section 2 does not specify Decode, the rep = 4 rule or the Decompress rule (they are defined only
  in 4b and 4c); no interval arithmetic; the worst case over residues of r h is the only thing proved, and the
  whole gap between rows A and B comes from it; not checked by this reader: 3.11, the certificates, the
  estimator rows, malicious ciphertexts. Three AI readings and no human one.

## 4d. Concrete hardness review of the two symbolic assumptions (2026-12-13; mine, AI only, no reader yet)
Full report: `HARDNESS_REVIEW_H1.md`; scripts and raw outputs in `hardness/`. Both hardness terms of 3.2 stay
symbolic; no estimator figure below is a bound on an advantage.

Decision-NTRU for the admitted law X | S(X):
- Support count (observation by Astra 6.3, re-derived in `hardness/support_count.py` with exact integers): every
  admitted key has ||(f,g)|| < 3387.1 by C1, so |supp(h)| / |R_q^x| < 2^-6593. The law is at statistical distance
  at least 1 - 2^-6593 from the uniform unit. This is not an efficient distinguisher; it means the assumption is computational only.
  (Corrected 2026-12-13 after Astra 6.3: I had written that support membership is the key-recovery problem; that
  equivalence is not established, since a witness must pass every admission stage and a distinguisher need not
  decide membership. Sharper exact counts, same script: 2^-6604 using the 2,048 signed rotations of each pair,
  2^-6618 with a maximum-entropy count of the integer points.)
- No published theorem applies. Stehle-Steinfeld Theorem 3 needs sigma >= 2n sqrt(ln(8nq)) q^(1/2+2eps), more than
  3.9 x 10^5 times the 74.8 used here. Pellet-Mary-Stehle's reductions are for other instance distributions
  (full paper not read). The Ducas-van Woerden fatigue estimate is for ternary secrets.
- Estimator (NTRU model, conditioning not modelled): key-recovery block size 975 (uSVP) / 954 (BDD), equal to
  the Falcon-1024 parameters in the same model; the dense-sublattice model reports no event for block sizes up to 1,023
  (corrected 2026-12-13: the estimator's printed 2048 is its fallback value; larger blocks were not evaluated).
- 0 refusals in 104 bounds the refusal probability by 2.84% (95%, one-sided). That is too weak to transfer
  hardness from the unconditioned law (the transfer carries an additive p), so dNTRU^x is assumed directly.

Five-sample ring-LWE:
- With the sample count passed explicitly (m from 768 to 5120), every lattice attack in the estimator is best at
  about 900 to 1,100 samples; samples three to five are not used. BKW and Arora-Ge need far more than 5,120.
- Under one convention for all rows (lowest log2 rop; ADPS16 classical / ADPS16 quantum / MATZOV):
  ternary 110.8 / 100.8 / 136.8; variance 1 (row A) 114.9 / 104.7 / 141.0; variance 2 122.6 / 111.6 / 148.0;
  ML-KEM-512 115.5 / 106.0 / 139.7; ML-KEM-768 173.45 / 159.70 / 195.24 (corrected 2026-12-13 after Astra 6.3:
  minimum over the sample sweep; was 174.3 / 160.0 / 196.4).
  The three rows are at the ML-KEM-512 level and 47.2 to 62.6 bits below ML-KEM-768 (row A: 54.2 to 58.5).
  This makes ring-LWE the weakest estimated component; it does not rank the two assumptions.
- These are plain-LWE proxies. The LPR and PRS reductions match the ring and modulus but not the error law
  (bounded, variance at most 2, against Gaussian of width omega(sqrt(log n))). Rank 1 is the most structured case.

Recommendation recorded, nothing adopted: N = 1024 with this q stays a valid vehicle for the proofs but does not
reach the section 0 baseline (ML-KEM-768) on the ring-LWE side; a larger dimension (2048), a module-NTRU
construction at total dimension about 1536, or a smaller q should be investigated. Row A stays the reference.

### 4e. N = 2048 feasibility study F1 (2026-12-13; exploratory, nothing adopted, one AI author)
Full report: `FEASIBILITY_N2048.md`. Both moduli 16,760,833 and 8,380,417 are prime and split x^2048 + 1. Forward-law
one-slot failure bounds (log2) for (q, du, dv, rep) = (16,760,833, 24, 3, 1), (16,760,833, 24, 4, 1),
(8,380,417, 23, 3, 2): -35.72, -51.75, -34.72 with the present width constant, 0.9 to 1.2 bits weaker with Falcon's
formula at N = 2048. No C0-C3, sampler or transfer certificate existed at N = 2048 at the time of F1 (see 4f). The plain-LWE estimator proxy puts
every N = 2048 row above the ML-KEM-768 figures; the estimator's NTRU model does not run at this size. The unmodified
Python pipeline generates valid keys and preimages at N = 2048 (sizes and extraction time about 2 times N = 1024),
but falcon.py's NTRU solver hung on one of seven candidates. N = 1024 and row A remain the reference.

### 4f. N = 2048 bounded generator and C0-C3 pilot P1 (2026-12-14; exploratory, nothing adopted, one AI author)
Full report: `PILOT_N2048.md`. The stalled F1 candidate is reproduced (the binary64 reduction loop at degree 4 grows
the coefficients instead of reducing them) and is solved by one exact integer reduction step; the pilot generator uses exact steps at degrees 2 and 4, a pass limit
4 + floor(gap/16) at degrees >= 8 and redraws on any refusal, so its key law is the proposal law conditioned on
those tests and on C0-C3. With the present width constant, 16 fresh keys at q = 16,760,833 and 8 at q = 8,380,417
all pass C0-C3 (worst centre bound 2^-24.79; smallest width margin 0.0008), with one reduction-limit refusal in
1,246 proposals. With 4,096 calls per extraction the pool budget ln R_513 is 0.002558 (65.5% of 2^-8), conditional
on 3.7, 3.10(a) and 3.11 read at N = 2048, which was not re-reviewed. Eleven merge levels give an underflow sum
below 107 p, still inside ETA. F1's capacity and estimator-gap wording are corrected there. A fresh AI reader of tag
`ibe-n2048-pilot-p1` (`REVIEW_N2048_P1_fresh_reader.md`) confirmed the exact step, the counts and the arithmetic, and
found four statements that did not follow, corrected after the tag: the pass limit is an empirical rule with about
1.5 times headroom at degree 1024; at degrees 8 to 512 the binary64 loop usually returns an unreduced pair silently;
the refused candidate is one unmodified falcon.py solves; the small width margins restate the norm test and do not
predict C2 refusals. The admitted law is defined by the concrete program and platform. Finite runs only; no
N = 2048 parameter is adopted and N = 1024 row A remains the reference.

### 4g. N = 2048 exact-reduction pilot P2 and the shared-coins four-slot correction (2026-12-14; exploratory, nothing adopted, one AI author)
Full report: `PILOT2_N2048.md`. P1's four-slot figures (−142.61, −206.60, −138.62) were the fourth power of an averaged
one-slot bound and are withdrawn (error found by Astra 6.3; 4b(c) at N = 1024 was not affected). With shared (r, e1)
the Chernoff bounds after transfer are −139.79, −201.51, −135.79 and the Gaussian-tail bounds −156.40, −218.91,
−151.95 (configuration 3: −152.60 with a V-dependent |a|_1 bound). P2 replaces the pass-limited binary64 reduction by
one exact integer step at every degree; for f invertible mod q the output is then the unique solution with projection
coefficients in [−1/2, 1/2), so the admitted law is the proposal law (norm test, f and g invertible mod q) conditioned on the P2 solver returning (which requires gcd(N(f), N(g)) = 1; this is sufficient, not necessary, for the equation to be solvable: corrected in 4h) and C0-C3, as evaluated on this platform. Both
seed-101 streams, P1's refused degree-8 candidate, seed 2026121491 proposal 123 (C3 2^-23.894) and the stalled F1
candidate are reproduced; 16 + 8 fresh keys pass C0-C3 with no setup refusal; four-slot shared-coin decryption gave 0
bit errors in 2,621,440 fresh-key bits. The exact solver took 17 to 22 s where P1's took 137 to 168 s (four paired runs, three keys, one machine; a fresh reader measured ratios 5.3 to 7.1). That reader (`REVIEW_N2048_P2_fresh_reader.md`) confirmed the bounds, the uniqueness proof and the tables by its own derivations and found two errors in the report text (g-invertibility omitted from the law; a wrong extraction-time range), corrected after the tag. Finite runs
only; pinned at `ibe-n2048-pilot-p2` for a fresh reader; N = 1024 row A remains the reference.

### 4h. N = 2048 pilot P3: corrections to 4g, interval reliability bounds, setup exception, sampler composition (2026-12-14; exploratory, nothing adopted, one AI author)
Full report: `PILOT3_N2048.md`. (i) Configuration 3: 4g's worst-case figure −151.95 used |w ± Jw|_1 <= 8N; pairwise
|x + y| + |x − y| = 2 max(|x|, |y|) <= 4 gives 4N, so T' = T − 2N holds and Astra's −152.40 is a valid bound (error
mine, shared by the P2 reader). Interval upper endpoints from the exact law (3 + 4z + z^4)^4096 / 8^4096, four slots
after transfer: −156.460, −218.985, −152.468 (worst-case shift) and −156.683, −219.238, −152.594 (V-dependent
shift); one slot −39.900, −56.113, −38.878. (ii) The P2 solver refuses whenever gcd(N(f), N(g)) != 1; a constructed
input with f, g in the two different primes above 5 is solvable, passes C0-C3 and is refused, so the admitted law is
conditioned on the concrete solver predicate, not on solvability. (iii) `centre_cert.cabs_hi` raises on inputs with
exact zeros (even-power f, g) because an interval product re * re can have a negative lower endpoint; this is an
arithmetic exception, not a refusal, and mpmath's ComplexResult is a ValueError, which the generators would have
counted as a refusal (no archived run contains one). A loader (`extract/n2048_p3.py`) takes the nonnegative upper
endpoint before the square root; it returns the same number wherever the original returns. The N = 1024 files are
not edited. (iv) The per-call certificate was regenerated (identical output); 536,854,528 calls give pool
ln R_513 <= 0.002557681197071, 65.476639% of 2^-8, conditional on 3.7, 3.10(a), 3.11 read at N = 2048 (no further
smoothing requirement found for the retained eta) and on C0-C3 per key. One extraction per modulus replayed at 300
bits lies inside the certificate box at all 4,096 calls. Finite runs and unreviewed derivations; N = 1024 row A
remains the reference.
After the tag: (v) a focused AI reader (not a human) found no error in any figure or proof step; one labelling error
in the outcome classes (four further raise sites are positivity refusals, not arithmetic exceptions) and two
citation errors are corrected; its own run estimates that about 2.2% of proposals are solvable but refused by the
solver (not rerun by me). (vi) 299 pre-fixed seeds at q = 16,760,833, first candidate reaching setup each: 299
certified, 0 refusals, 0 arithmetic exceptions; one-sided 95% limit 0.997% on the first-setup non-certification
rate for this program, platform and modulus; worst C3 bound 2^-24.005. Finite measurement; nothing adopted.

### 4i. N = 2048 pilot P4: solver refusals classified, common setup v1, fixed-size records, configuration 2 end to end (2026-12-14; exploratory, nothing adopted, one AI author)

Full report: `PILOT4_N2048.md`. Starts from `b1aff79`; the solver predicate is P3's, unchanged; tags p1-p3 unmoved.
- **Solver refusals.** Of the 113 "gcd" refusals of the P3 trial, 101 are impossible (f(1), g(1) both even: the unique
  prime above 2 divides f G - g F) and 12 are solvable: h = f + a g, a in {1, -1}, is accepted by the same solver and
  F = U - a G solves the original equation. All 12 certify. Seed 2026121894 proposal 12 has C3 bound 2^-23.4846 and is
  kept as a regression case; it is not a key of the generator, whose admitted law is unchanged.
- **Setup v1** (`extract/setup_v1.py`): one implementation for N = 1024 and N = 2048, explicit positivity checks at the
  six raise sites, typed refusals (`NotCertified`, `PositivityRefusal`), everything else an arithmetic exception. Agrees
  with the pinned programs on 13 keys (every reported number). Row A's generator is NOT switched to it.
- **Fixed-size record.** A 3,904-byte Rice (k = 12) payload overflows on some slot of a 131,072-slot pool with
  probability < 2^-357.1 (interval; forward law, then the one-identity transfer; conditional on the transfer premises).
- **Configuration 2 prototype** (`extract/c2_scheme.py`, `c2_store.py`, `c2_test.py`): test encodings, domain separation,
  slot selection, tag check, and a receiver state machine that syncs the burn of the four records before any key is
  released. All survival patterns, replay, malformed inputs, overlapping decapsulations, 60 crash cases and rollback
  behave as specified on a 64-slot test pool. Restoring the store together with its counter makes the original
  ciphertext decrypt again; physical erasure and in-memory erasure are not established.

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

## 7. If this is taken further (status updated 2026-12-11)
1. Second reader for section 3. Partly done: 3.7 to 3.11 and the C3 constants have fresh-reader reports; the
   outer theorem of 3.2 in its current form has not been read independently.
2. Replace `params.py` with the lattice estimator and an exact failure computation. Done for the three rows:
   4a (estimator, includes bdd and dual-hybrid) and 4b (proved honest-failure bounds). Neither has had a reader;
   no bound for malicious ciphertexts.
3. Prototype with the ML-DSA modulus at N = 1024 and time KeyGen, Enc and Dec. Extraction only (5a, Python);
   Enc and Dec open.
4. Read the full text of Cini et al., Goeth et al. and ePrint 2026/1449 for overlap. Open.
5. Human cryptographic review. Open.
6. Decide the dimension question raised by 4d (N = 2048, module-NTRU near total dimension 1536, or smaller q)
   before further work on N = 1024 compression rows. Open; Ng's decision.
