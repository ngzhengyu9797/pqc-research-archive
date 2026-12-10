# Four-slot pool KEM: classical random-oracle argument for Alice's secrecy

Status: PROOF WRITTEN BY ME. Classical random-oracle model only. Independent-seed version.
Two assumptions audited by an independent reviewer on 2026-12-10: [REVIEW_FOUR_SLOT.md](REVIEW_FOUR_SLOT.md).
Outcome of the review: neither Adv_P4 nor delta was supported; both were left symbolic.
Since then delta has a source (section 3b, Stehle 2026/3104) and Adv_P4 is reduced to two module-LWE
assumptions (section 2a), both in the three-oracle model M only. Sections 2a and 3b are unreviewed.
Sections 0 to 3 are otherwise as first written; corrections from the review are in section 3a and section 4.
The rest of the proof (experiment, hops G0 to G3, reading of Cini et al. and Derler et al.) has had no second reader.
Implemented in proto/ (see FOUR_SLOT_BENCH.md).
Sources read by me: Derler et al. (ePrint 2018/199) Definitions 2-9, Fig. 2-3, Theorem 3 and its proof;
Cini et al. (ePrint 2020/1548) Definitions 13-18, Fig. 12, 14, 15, Theorem 10 and Appendix B.4;
Alwen et al. (ePrint 2022/1046) Fig. 2, section 3 intro. After the review I checked in the primary texts:
Katsumata et al. (ePrint 2020/1107) Lemma 5.1, Fig. 5, section 6.2 and Remark 6.1; FIPS 203 section 3.2.
Not checked by me: the reviewer's readings of Hofheinz et al. and Almeida et al.

## 0. Scheme as proved (one simplification against section 5.1)
Parameters: ML-KEM-768 module arithmetic and compression; N = 131,072; G, Hs independent random oracles.
KGen: seed rho -> A. For i in [N]: independent 32-byte seed -> (s_i, e_i), t_i = A s_i + e_i.
      pk = (rho, t_1..t_N); h = digest(pk). sk_0 = (seed_1..seed_N). No other secret exists.
Enc:  m random 32 B; (coins, K) = G(m, h); u = Compress(A^T r + e1); (i_1..i_4) = Hs(u, h), distinct;
      v_j = Compress(t_ij^T r + e2_j + Encode(m)); C = (u, v_1..v_4), 1,472 B. Output (C, K).
Punc(sk, C): erase seed_i for the four slots Hs(u, h). Defined for any 1,472-byte string.
Dec(sk, C): slots = Hs(u, h). If all four are erased return REJECT. Take the first surviving slot j,
      m' = Decode(v_j - s_ij^T u), (coins', K') = G(m', h); if Enc(pk; coins', m') != C return REJECT; else K'.
Bob's deployed decapsulation is Dec, then Punc only if Dec accepted.
Simplification: K is read from G(m, h) as in Derler et al.; the extra hash of the ciphertext in section 5.1 is
dropped. Ciphertext unchanged; sender work slightly lower.

## 1. Security experiment (Derler et al., Fig. 2, IND-CCA; current key used for decapsulation)
1. (pk, sk_0) <- KGen. (C*, K_0) <- Enc(pk). K_1 uniform. Bit b. Adversary gets (pk, C*, K_b), oracles G, Hs.
2. Punc(C): any string, any number of times, any order. sk <- Punc(sk, C); C is added to the list L.
3. Dec(C): any C != C*, answered with the CURRENT key. Decapsulation queries do not puncture.
4. Corr: returns the entire current sk if C* is in L, otherwise nothing. Allowed once C* is in L; Punc and Dec
   queries may continue afterwards.
5. Adversary outputs b'. Advantage = |Pr[b' = b] - 1/2|.
What Bob reveals at Corr: every unerased seed_i, and (implicitly) which indices are erased. Not revealed, because
they no longer exist: the four seeds of Hs(u*, h), m*, the coins, K_0.
The model is stronger than the test case: the adversary punctures on arbitrary strings, chooses the order, and
sees which slots are erased. Decapsulation queries with the same u* and altered v_j ARE allowed before Corr and
are answered using a challenge-slot secret.

## 2. Step 1: planting (chosen-plaintext level, with Punc and Corr, no Dec)
Target problem P4: four-recipient Kyber768 encryption with shared A and shared r, no corruptions:
given rho, four honest keys t*_1..t*_4 and (u*, v*_1..v*_4) encrypting m_b for adversary-chosen m_0, m_1, guess b.
Reduction B:
 a. Receive rho and t*_1..t*_4. Choose m_0, m_1 uniformly, submit, receive (u*, v*_1..v*_4).
    B learns u* here, BEFORE the adversary A has been started.
 b. Choose four distinct indices I* uniformly in [N]. Generate the other N - 4 keys honestly from own seeds
    under rho. Put t*_j at I*_j. Compute h.
 c. Define Hs(u*, h) := I*. No earlier query exists, because A has not run and h did not exist before step b.
 d. Start A on (pk, C* = (u*, v*)). Answer all other Hs and G queries by lazy sampling.
 e. Punc(C): compute Hs(u, h), mark those indices erased.
 f. Corr (only once C* is in L, so I* is erased): return every unerased seed. All of them are B's own.
Simulation failure probability: 0. In the real experiment the slots are a uniform distinct 4-tuple independent of
the keys (Hs is a random function evaluated at a fresh point), and all N keys are independent and identically
distributed; B's choice has exactly that joint distribution. Loss depending on N: none in this step.
Why no doubling is needed: Alwen et al.'s commitment problem arises when the adversary chooses the challenge
recipients after seeing keys and corrupting. Here an honest sender's recipients are an oracle output, so the
reduction can fix them before any key is shown.
This is the same shape as Cini et al.'s chosen-plaintext proof for the IBE-based scheme (guess the identities
in advance), except their guess costs a factor and this one does not because B programs Hs.

## 2a. Bound on Adv_P4 in model M (added 2026-12-10; mine, unreviewed)
Model M is that of section 3b: SHA3-512, SHAKE128, SHAKE256 independent random oracles, all queryable.
Source: Katsumata et al. (ePrint 2020/1107) Def. 2.1, Def. 3.4, Fig. 5, Lemma 5.1 and its proof, read in the
primary text. Their LWE_{n1,n2,n3}: A uniform in R_q^{n1 x n2}, S in D_s^{n2 x n3}, E in D_e^{n1 x n3}, distinguish
(A, AS + E) from uniform. Here R_q = Z_3329[X]/(X^256 + 1) and D_s = D_e = centred binomial, eta = 2.

Game P4 (exactly what `fs_pool_gen` and `enc_det` compute for four keys). The challenger samples rho, four seeds
sigma_1..sigma_4 and coins, all uniform 32-byte strings. A = SHAKE128(rho, .). (s_j, e_j) = SHAKE256(sigma_j,
nonces 0-5), t_j = A s_j + e_j. The adversary gets rho and t_1..t_4, outputs m_0, m_1, and receives
u = Compress_10(A^T r + e1), v_j = Compress_4(t_j^T r + e2_j + Encode(m_b)), with (r, e1, e2_1..e2_4) =
SHAKE256(coins, nonces 0-9). It may query SHAKE128 and SHAKE256 throughout; Q counts its distinct SHAKE256
prefixes (defined at H1).
It never receives sigma_j or coins. Adv_P4 = |Pr[b' = b] - 1/2|.

Three kinds of seed, and who holds them:
- Four challenge-key seeds sigma_j: inside the P4 challenger, never output. In the pool game they are erased by
  Punc(C*) before Corr is allowed, so nothing ever has to reveal them.
- Encryption coins: inside the P4 challenger. In the pool game they are the second half of G(m*, h), which the
  adversary learns only by querying G(m*, h); that query is the event A0 at which the section 3 reduction stops.
- The other N - 4 pool seeds: chosen by the section 2 reduction B, which is the P4 ADVERSARY. B derives those
  keys by querying SHAKE256 itself and can reveal the seeds at Corr; the oracle table is the same one, so the
  revealed seeds reproduce the published keys. They cost P4 nothing except that B's prefixes count in Q.

Games. In each, the adversary sees rho, t_1..t_4, the oracle answers and the compressed challenge.
 H0. P4 as above.
 H1. (s_j, e_j) and (r, e1, e2_1..e2_4) are all sampled directly as centred binomials; sigma_j and coins no
     longer exist. (Corrected 2026-12-10 after Ng's check: keys and encryption use the same nonces 0-5, so
     coins = sigma_j gives r = s_j and e1 = e_j in H0 with no adversary query. The five hidden prefixes are
     therefore replaced together.) SHAKE256 output bits map exactly to centred binomial samples, so H0 and H1
     differ only if (a) two of the five hidden strings sigma_1..sigma_4, coins coincide: at most 10 / 2^256
     (10 pairs), or (b) a relevant SHAKE256 query has one of them as its 32-byte prefix: at most 5 Q / 2^256.
     Until (b) the adversary's view is independent of the five strings.
     Q = number of DISTINCT 32-byte prefixes among the 33-byte SHAKE256 queries of the P4 adversary, the pool
     reduction's own work included. One pool seed is one prefix, however many nonces are expanded from it.
     |Pr[H0] - Pr[H1]| <= (5 Q + 10) / 2^256.
 H2. (Merged into H1.) From here on SHAKE256 is an ordinary lazily sampled oracle unrelated to the challenge.
 H3. t_1..t_4 uniform. Reduction to LWE_{3,3,4} (3 samples per secret, 4 secrets under one matrix): it receives
     (A, B), picks rho itself, programs SHAKE128(rho, i, j) so that rejection sampling yields A, gives rho and
     the columns of B as keys, and runs encryption honestly. Programming is perfect: rho is chosen before the
     adversary starts, and a uniform output stream conditioned on parsing to a given polynomial is sampled by
     interleaving the given coefficients with uniform rejected values (uniform bytes after the 256th coefficient).
     The NTT is a bijection, so a uniform A in the NTT domain is a uniform A.
     |Pr[H2] - Pr[H3]| <= Adv_LWE{3,3,4}  (<= 4 Adv_LWE{3,3,1} by a hybrid over the keys; A is public).
 H4. The uncompressed (u, v_1..v_4) are uniform, then compressed. Reduction to LWE_{7,3,1} (7 samples, 1 secret
     r): the 7 x 3 matrix is A^T stacked on t_1^T..t_4^T, uniform because the t_j are uniform in H3. The reduction
     programs SHAKE128 as in H3, adds Encode(m_b) to the last four samples and applies Compress. Compression is a
     public function of the uncompressed values, so it costs nothing.
     |Pr[H3] - Pr[H4]| <= Adv_LWE{7,3,1}.
     In H4 each v_j is uniform plus Encode(m_b), hence uniform: Pr[H4] = 1/2.
Result:
  Adv_P4 <= Adv_LWE{3,3,4} + Adv_LWE{7,3,1} + (5 Q + 10) / 2^256.
H3 and H4 are Games 2 and 3 of Lemma 5.1 with n = 3, m = m-bar = 1, N = 4 (checked by Ng); H1, the oracle programming and
the compression step are mine. No step failed; every distribution is simulated exactly up to the stated events.

Use inside the pool proof (sections 2 and 3). B also has to give the pool adversary the slot hash, which is
SHAKE128 on 993-byte inputs. P4 uses SHAKE128 only on 34-byte inputs, so B answers 993-byte queries itself and
can program Hs(u*, h) as in section 2 step c; all other queries are forwarded. B's own SHAKE256 prefixes are the
N - 4 pool seeds and the coins of messages on the G-list (for the G2 decapsulation simulation), so
  Q <= q_P + q_G + N  (conservative: q_P counts raw adversary queries, not distinct prefixes).
Coincidences among pool seeds need no term: in the real game all N seeds are independent uniform strings, and
in B's simulation the four hidden ones and B's N - 4 are too, so the joint distribution of the keys is identical.
A coincidence between a challenge seed and anything B or the adversary queries is the H1 event, counted above.
Not covered: quantum adversaries (H1 and the query counts are classical); a hardness estimate for
LWE{7,3,1} and LWE{3,3,4} at eta = 2.

## 3. Step 2: chosen-ciphertext security (direct proof; Theorem 10 does not apply verbatim)
Closest theorem: Cini et al., Theorem 10 (Derler et al.'s Theorem 3 with negligible errors allowed).
Hypotheses checked for this scheme:
- Separable randomness: holds (m is read from the random tape).
- Publicly checkable puncturing: holds exactly. Dec returns REJECT at the chosen-plaintext level iff all four
  slots of Hs(u, h) are erased, computable from pk and L. Lattice decoding always outputs some m.
- No false negatives: holds exactly.
- Spreadness: needed; see gamma below.
- Semi-correctness of punctured keys "for any C": FAILS. A malformed C whose v_1 and v_2 encode different
  messages decrypts differently under different surviving slots, with certainty.
- Correctness of the initial key: holds only with error, and Theorem 10 charges that error once per game hop
  (3 delta), not once per adversary query. With an adversary who chooses m, I do not see how that is justified.
So I replace their Games 3 to 6 with one hop. Games:
 G0. The experiment of section 1.
 G1. Dec additionally rejects if the decoded m' was never queried to G by the adversary.
     Differs only if an unqueried m' re-encrypts to C: at most q_D / 2^gamma (proved in section 3c:
     q_D [ 2^-543.37 + (q_P + q_G + N + 1) / 2^256 ]).
 FAIL: some m queried to G (or m*) has an honest ciphertext Enc(pk; G(m, h), m) for which one of its four
     slot keys, taken from sk_0, decodes to something other than m.
     Pr[FAIL] <= (q_G + 1) x N x delta, delta = one-key failure probability maximised over messages
     (union bound over all N keys; the adversary may know every surviving secret after Corr).
 G2. Dec uses no secret: reject if all four slots are erased; otherwise search the adversary's G-list for an m
     with Enc(pk; G(m, h), m) = C; return its K, or reject.
     Equal to G1 unless FAIL: if G1 accepts, its m' is on the list and re-encrypts to C; if the list has such
     an m, then without FAIL the first surviving slot decodes to that same m, so G1 accepts with the same K.
     The inconsistent-slot ciphertexts above are rejected in both games: no single m re-encrypts to them.
 G3. Until the adversary queries G(m*, h), K_0 is independent of its view. Let that query event be A0.
     An adversary for the section 2 game (with Dec simulated as in G2, m_0 and m_1 playing m*) detects A0:
     Pr[A0] <= 2 Adv_P4(B) + q_G / 2^256.
Result:
  Adv_IND-CCA(A) <= 2 Adv_P4(B) + q_G / 2^256 + q_D / 2^gamma + (q_G + 1) N delta.
(The constant 2 depends on the advantage convention; I did not optimise it.)

## 3a. Statement after review and sections 2a, 3b, 3c (supersedes the result line above)
Classical adversary, model M, independent-seed version, game of section 1:
  Adv_IND-CCA(A) <= 2 [ Adv_LWE{3,3,4} + Adv_LWE{7,3,1} ]
                    + q_D 2^-543.37
                    + (q_G + 1) 4 x 2^-163.86
                    + [ 2 q_G + 10 (q_P + q_G + N) + 20
                        + (q_G + 1 + q_D)(q_P + q_G + N + 1) ] / 2^256.
Changes against the first result line: the G3 constant on q_G / 2^256 is 2; Adv_P4 is expanded by section 2a
(constant 20 = 2 x 10 after the five-prefix correction); the decoding term is Lemma F4 of section 3b (factor 4,
not N); the oracle terms replace eps_PRF; q_D / 2^gamma is replaced by section 3c.
At q_G = q_P = q_D = 2^64: decoding failure 2^-97.86 (largest statistical term), oracle terms 2^-126.0 in total
(sections 3b and 3c contribute 2^-127 each), fresh-noise re-encryption guess 2^-479.37.
How FAIL is carried: G1 -> G2 needs only FAIL subset of FAIL4 (section 3b), bounded in G1 where Hs is an honest
oracle. G3's reduction simulates G2 itself (programming Hs perfectly, section 2 step c), so FAIL is not
re-evaluated under programming. G2 and G3 have had no second reader.
Every hop is mine and unreviewed except where a published statement is cited or Ng's check is noted.

## 3b. Decoding-failure term: where Stehle's key-aware bound applies (added 2026-12-10)
Source: Stehle, "ML-KEM's Failure Probability is Tiny, Provably", ePrint 2026/3104, Theorem 2 and section 2.2.
Read by me in the machine-generated full text at opencryptology.org/2026/3104/text (the ePrint PDF was not
reachable from this machine). I read the statement, the model and the definition; I did NOT check its proof or
its Lean formalisation.
What the theorem states: K-PKE with the ML-KEM-768 parameters (k = 3, eta1 = eta2 = 2, d_u = 10, d_v = 4), with A
uniform and s, e, r, e1, e2 independent centred binomial samples, is delta-correct in the sense of Hofheinz et al.,
  E_{(A,s,e)} [ max_m Pr_{(r,e1,e2)} [ Dec(s, Enc((A,t), m; r, e1, e2)) != m ] ] <= delta_S = 2^-163.86,
and 2^-164.86 for a message fixed before the key pair. The first is the quantity called delta_HHK in section 3a.

Model M (needed for everything in this section). SHA3-512, SHAKE128 and SHAKE256 are three independent random
oracles, all queryable by the adversary (q_G, q_X, q_P queries). The scheme's uses are on disjoint inputs:
  SHA3-512 : G(m, h), 64-byte input -> (K, coins)                                   [fourslot.c G()]
  SHAKE128 : matrix A from (rho, i, j), 34-byte input                               [gen_matrix]
             slots Hs from (0x53, h, u), 993-byte input                             [fs_slots]
  SHAKE256 : key noise from (seed_i, nonce): s at 0-2, e at 3-5; 33-byte input     [derive_s, fs_pool_gen]
             encryption noise from (coins, nonce): r at 0-2, e1 at 3-5, e2_j at 5+j [enc_det]
             pool digest h from (rho, pool), 144 MiB input                          [fs_pool_hash]
Different input lengths make the matrix and slot uses, and the noise and digest uses, independent oracles.

Lemma F (one pool key). Fix all N key pairs, the oracle Hs, a message m and an index i. Let r, e1 and
e2_1..e2_4 be independent centred binomial samples. Let J be the position of i in Hs(u, h), u = Compress(A^T r +
e1), or "none". Let E_i = { J != none and Decode(v_J - s_i^T u) != m }, with v_J = Compress(t_i^T r + e2_J +
Encode(m)). Then Pr[E_i] <= delta_i := max_m' Pr_{(r,e1,e2)}[ Dec(s_i, Enc((A,t_i), m'; r, e1, e2)) != m' ].
Proof. J is a function of (r, e1) and Hs only. Set e2' = e2_J if J != none and e2' = e2_1 otherwise. Given
(r, e1), each e2_j is a fresh sample independent of J, so (r, e1, e2') has exactly the distribution of K-PKE
encryption randomness. On E_i the single-key ciphertext Enc((A,t_i), m; r, e1, e2') equals (u, v_J) and decodes
wrongly under s_i. Hence E_i is contained in a single-key failure event for message m, of probability <= delta_i.
No factor 4: key i sits in at most one position, and its position is fixed before that position's noise is used.

Corollary (the FAIL event of section 3). In model M,
  Pr[FAIL] <= (q_G + 1) N delta_S + (q_G + 1)(q_P + q_G + N + 1) / 2^256.
Steps, each with the game step it rests on:
 1. Matrix. rho is sampled by KGen before the adversary runs, so A = SHAKE128(rho, .) is uniform (rejection
    sampling is exact). Later queries by the adversary return the same A; nothing is replaced. Sharing A across
    the pool is harmless: for each fixed i, (A, s_i, e_i) has the single-key KeyGen distribution, which is all
    that E[delta_i] <= delta_S needs. The N keys need not be independent of each other for a union bound.
 2. Key noise. The N seeds are sampled by KGen; for each fixed i, (s_i, e_i) are oracle outputs at a fresh point,
    so centred binomial. Two pool seeds may coincide; that makes two keys equal but leaves each key's own
    distribution unchanged, and the sum over the pool uses only those individual distributions, so no term is
    needed for it here. (The last term of the Corollary counts something else: new coins hitting a used prefix,
    step 3.) When Corr reveals the surviving seeds,
    the adversary can recompute those secrets from the same oracle table: consistent, and it only helps the
    adversary choose m, which the maximum in delta_i already allows. FAIL is defined on sk_0, erased keys included.
 3. Encryption noise. When G(m, h) is first queried (by the adversary, or by the game for m*), coins is a fresh
    uniform 32-byte string. Unless coins equals a string already used as a SHAKE256 prefix (an adversary query, an
    earlier coins, a pool seed: at most q_P + q_G + N + 1 values; this is the last term), the ten noise values
    are sampled at that moment, independently of the keys, of Hs, of m and of the whole history. Lemma F applies
    with the m of that query. The adversary sees coins only after this sampling, and FAIL for that query is by
    then determined; re-deriving the noise from coins returns the same values.
 4. Union bound. Sum Lemma F over the N keys (expectation over keys, linearity), then over the q_G + 1 queries.
Numeric value in model M, decoding-failure contribution alone: at q_G = 2^64, 2^-82.86 (collision term 2^-127 at
q_P = 2^64). At q_G = 2^100: 2^-46.86.

Lemma F4 (factor 4 instead of N; argument by Ng 2026-12-10, checked by me, otherwise unreviewed).
In model M, in the honest-pool game (Hs not programmed),
  Pr[FAIL] <= (q_G + 1) x 4 x 2^-163.86 + (q_G + 1)(q_P + q_G + N + 1) / 2^256.
 1. Numbered tuples. Pre-sample q_G + 1 independent noise tuples T_t = (r, e1, e2_1..e2_4), independent of the
    pool, Hs and everything else. The t-th fresh relevant G-query (the challenge included) gets coins; unless
    coins is an already used SHAKE256 prefix (the last term, as in the Corollary), SHAKE256(coins, .) is set to
    T_t. This is ordinary lazy sampling from a pre-sampled tape, so the execution is distributed as before.
 2. Witness events. For t, position j in 1..4 and b in {0,1}, let u_t = Compress(A^T r + e1), I = Hs(u_t, h)_j and
    W_{t,j,b} = { Decode(v - s_I^T u_t) != b^256, v = Compress(t_I^T r + e2_j + Encode(b^256)) }.
    W is a function of (pool, Hs, T_t) only. It is defined whether or not the adversary ever makes a t-th
    query, and involves no message of the adversary's.
 3. FAIL is contained in the union of the W. Suppose the t-th query has message m and slot key j decodes bit k
    wrongly. u_t, the slots and s_I^T u_t do not depend on m. Coefficient k of v is
    Compress_4(coefficient k of (t_I^T r + e2_j) + m_k x 1665), and bit k of Decode depends only on coefficient
    k of v - s_I^T u_t. So bit k also fails for the message b^256 with b = m_k and the same tuple: W_{t,j,m_k}.
    Checked against the code: `enc_det` (poly_frommsg, poly_add, poly_compress) and `fs_dec` (poly_sub,
    poly_tomsg) are coefficientwise, and `proto/test_witness.c` compares the ciphertexts of m, 0^256 and 1^256
    under the same coins: 20,000 trials, 20,480,000 coefficients, 0 mismatches, u identical.
 4. Pr[W_{t,j,b}] <= 2^-164.86. Given (pool, T_t), the input (u_t, h) is fixed and Hs is independent of both, so
    I is independent of (pool, T_t). Each pool key has the single-key KeyGen marginal with the shared uniform A
    (steps 1 and 2 of the Corollary), so (A, s_I, e_I, r, e1, e2_j) has exactly the K-PKE distribution with the
    fixed message b^256, and Stehle's Theorem 2, first claim ("for every message m"), applies. No conditioning
    on the adversary's transcript, on which queries it reaches, or on its earlier Hs queries is used.
 5. Union over 2 witnesses, 4 positions, q_G + 1 tuples: (q_G + 1) x 8 x 2^-164.86.
 Call the union FAIL4. At q_G = 2^64: 2^-97.86 (was 2^-82.86 with the factor N). The Corollary above remains
 valid but is superseded. Scope: Hs must be an honest oracle where FAIL4 is bounded; see section 3a for G2, G3.

Missing step in sections 1 to 3 as written: they have no game in which SHAKE256 and SHAKE128 are oracles the
adversary can query. Model M and step 3 above supply it for the FAIL term; section 2a supplies it for Adv_P4.

## 3c. Re-encryption guess, G0 -> G1 (added 2026-12-10; mine, unreviewed)
Claim, model M, exact seeded prototype:
  |Pr[G0] - Pr[G1]| <= q_D [ 2^-543.37 + (q_P + q_G + N + 1) / 2^256 ],
i.e. gamma >= 543.37 in expectation over the matrix, plus a priced exceptional event.

What differs. G0 and G1 differ at a Dec query C = (u, v_1..v_4) != C* only if the decoded m' was not queried
to G by the adversary and Enc(pk; G(m', h), m') = C. Call this BAD.
1. Challenge message. If m' = m*, G(m*, h) is defined (by the challenger) and Enc(pk; G(m*, h), m*) = C* != C,
   so both games reject. BAD needs m' != m*.
2. Repeated Dec queries. G0 and G1 are identical until BAD, so Pr[BAD in G0] = Pr[BAD in G1]. In G1, Dec never
   evaluates G(m', h) for an m' the adversary has not queried. So at Dec query i, the value G(m'_i, h) has
   not been sampled, whatever earlier Dec queries decoded to m'_i (in G0 those earlier rejections would leak
   that certain ciphertexts are wrong; in G1 they leak nothing). Sample it at query i for the analysis.
3. What is fixed at query i: rho and A, the N pool keys, h, the erasure state and any revealed seeds, C*,
   all oracle tables so far, the adversary's state, hence C_i, the slot and m'_i. What is random: the 64
   bytes G(m'_i, h); its second half is coins, uniform and independent of everything fixed.
4. Prior SHAKE256 queries. If coins is not the prefix of any earlier SHAKE256 query, the outputs at
   (coins, nonces 0-9) are fresh, so (r, e1, e2_1..e2_4) are independent centred binomials, independent of
   everything fixed. Earlier prefixes: the adversary's (<= q_P), re-encryptions for adversary-queried G
   inputs (<= q_G), pool seeds (<= N), challenge coins (1). Exceptional event per query:
   (q_P + q_G + N + 1) / 2^256. This is the whole transfer from independent noise to the 32-byte expansion.
5. So Pr[BAD at i] <= p_A + (q_P + q_G + N + 1) / 2^256, with
   p_A = max over u of Pr_{r, e1}[ Compress_10(A^T r + e1) = u ]  (the v_j are ignored: factor <= 1).
   p_A depends only on A. A is uniform (model M, section 2a H3 remark) and fixed before the adversary runs;
   the adversary knows A and picks u adaptively, which the maximum covers. Summing over queries:
   Pr[BAD] <= q_D ( E_A[p_A] + (q_P + q_G + N + 1) / 2^256 ).

Lemma G. E_A[p_A] <= 2^-543.37.
 a. p_A^2 <= CP_A = Pr[ Compress(A^T r + e1) = Compress(A^T r' + e1') ] for independent (r, e1), (r', e1'),
    and E[p_A] <= sqrt(E[CP_A]) (Jensen).
 b. Compress_10 preimages are 3 or 4 consecutive residues mod q (enumerated: 767 of size 3, 257 of size 4),
    so equal compressions force every coefficient of A^T d + (e1 - e1'), d = r - r', into [-3, 3] mod q:
    A^T d lies in a fixed translate of the box [-3, 3]^768.
 c. R_q splits into 128 slots, each a field of size q^2. Let Z = set of slots where all three components of d
    vanish, z = |Z|. For uniform A the three components of A^T d are independent and uniform on the ideal I_Z
    of elements vanishing on Z (Stehle 2026/3104, Lemma 5; elementary). I_Z is an F_q-subspace of dimension
    2 (128 - z), so it has an information set of that many coordinates and at most 7^(2(128 - z)) points in
    any translate of a side-7 box. Pr_A[b | d] <= (7/q)^(6 (128 - z)).
 d. Fix r and a slot set Z. Reduction mod the slots in Z is a surjective F_q-linear map onto F_q^(2z); pick 2z
    coordinates on which it is bijective. For any values of the other coordinates of r', exactly one value on
    those 2z makes r' = r on Z, and independent coefficients each hit a given value with probability <= 3/8.
    Over three components: Pr[d vanishes on Z] <= (3/8)^(6z).
 e. E_A[CP_A] <= sum over Z of (3/8)^(6|Z|) (7/q)^(6 (128 - |Z|)) = ((3/8)^6 + (7/3329)^6)^128 = 2^-1086.75.
    (The term Z = all slots is r = r'; the box condition on e1 - e1' is then dropped.) Square root: 2^-543.37.
 The bound is dominated by r = r'; it is loose (3/8 instead of the collision probability 70/256) and I did not
 tighten it. It is an expectation over A, which is what a sum over queries needs; it says nothing for a fixed
 bad A.
At q_D = q_G = q_P = 2^64: q_D 2^-543.37 = 2^-479.37; exceptional term 2^64 (2^65 + 2^17 + 1) / 2^256 = 2^-127
(corrected; I had miscounted the prefixes as 3 x 2^64). The 543.37 bits are a bound on the matrix-averaged
maximum point probability under fresh independent noise; the seeded hop is the full two-term inequality, 2^-127.
Section 3c was checked by Ng (exponents 1086.7488 and 543.3744 recomputed).
The earlier gamma >= 71 was a worst-case count over e1 for fixed r and A; it is superseded.

## 4. Terms
| Term | Value | Status |
|---|---|---|
| Adv_P4 | <= Adv_LWE{3,3,4} + Adv_LWE{7,3,1} + (5 Q + 10) / 2^256 in model M, Q <= q_P + q_G + N distinct SHAKE256 prefixes (section 2a) | Rank-3 module-LWE, eta = 2: keys 3 samples and 4 secrets under one matrix; ciphertext 7 samples and 1 secret. The two LWE hops are Katsumata et al. Lemma 5.1 (checked by Ng, with the compression and matrix-seed steps); the five-prefix step is as corrected by Ng. No hardness estimate yet (Kyber's own ciphertext step uses 4 samples) |
| q_D / 2^gamma | q_D [ 2^-543.37 + (q_P + q_G + N + 1) / 2^256 ] in model M (section 3c): 2^-127 at 2^64 queries each | Lemma G, mine, checked by Ng; uses Stehle Lemma 5 for the law of A^T d. Expectation over the matrix |
| Decoding failure | (q_G + 1) x 4 x 2^-163.86 + (q_G + 1)(q_P + q_G + N + 1) / 2^256 in model M (section 3b, Lemma F4): 2^-97.86 at q_G = 2^64 | Stehle 2026/3104 Theorem 2, fixed-message claim (preprint; statement read, proof not checked by me) plus Ng's two-witness argument, checked by me against the code. Outside model M the term stays symbolic |
| Factor N | replaced by 4 (Lemma F4) | The earlier N-factor Corollary remains valid and weaker |
| Carol's 2^-20 | does not appear | Delivery only; puncturing is checked exactly, so false positives cost Alice nothing |
Pool-size dependence of Alice's bound: only N inside the 2^-256 oracle terms.
Sourced after the review: the Stehle bound is ePrint 2026/3104, which the review did not find.

## 5. Not covered
- Quantum random-oracle model (G1, G2 and the list search are classical arguments).
- Tree-derived seeds (adds a punctured-PRF hop; not written).
- A proved delta for adversarially chosen, key-dependent messages.
- Security of other senders' ciphertexts sent after Corr (none: the state is copied).
- Delivery against an adversary who sees Carol's ciphertext first (section 5.3 of the companion note).
- Independent review beyond the two terms audited in REVIEW_FOUR_SLOT.md.
- Review of sections 2a and 3b; hardness estimates for LWE{7,3,1} and LWE{3,3,4}.
- Review of section 3c (Lemma G).
