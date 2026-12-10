# Four-slot pool KEM: classical random-oracle argument for Alice's secrecy

Status: PROOF WRITTEN BY ME. Classical random-oracle model only. Independent-seed version.
Two assumptions audited by an independent reviewer on 2026-12-10: [REVIEW_FOUR_SLOT.md](REVIEW_FOUR_SLOT.md).
Outcome of the review: neither Adv_P4 nor delta was supported; both were left symbolic.
Since then delta has a source (section 3b, Stehle 2026/3104, random-oracle model only). Adv_P4 is still SYMBOLIC.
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
     Differs only if an unqueried m' re-encrypts to C: at most q_D / 2^gamma.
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

## 3a. Corrected statement after review (supersedes the result line above)
  Adv_IND-CCA(A) <= 2 Adv_P4(B) + 2 q_G / 2^256 + q_D / 2^gamma + (q_G + 1) N delta_HHK + eps_PRF.
Changes: the G3 constant on q_G / 2^256 is 2, not 1. eps_PRF is new: the scheme derives r, e1, e2_1..e2_4 from one
32-byte coins string (SHAKE-256, nonces 0-9) and each (s_i, e_i) from a 32-byte seed; sections 0 to 3 treated them
as true samples. Section 0 should have stated that derivation.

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
 2. Key noise. The N seeds are sampled by KGen; (s_i, e_i) are oracle outputs at fresh points, so independent
    centred binomials unless two seeds coincide (inside the last term). When Corr reveals the surviving seeds,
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

Missing step in sections 1 to 3 as written: they have no game in which SHAKE256 and SHAKE128 are oracles the
adversary can query. Model M and step 3 above supply it for the FAIL term only. The same gap on the
chosen-plaintext side (challenge seeds and challenge coins as oracle inputs in the P4 reduction) is NOT
closed here; it stays inside Adv_P4 and eps_PRF.

## 4. Terms
| Term | Value | Status |
|---|---|---|
| Adv_P4 | SYMBOLIC. IND-CPA advantage (Katsumata et al. Def. 3.4, N = 4) against the encryption as implemented | Not published. Katsumata et al. Lemma 5.1 covers the uncompressed scheme of their Fig. 5 with independently sampled noise; they state no theorem for compressed Kyber. Reviewer's unpublished bridge: compression is public post-processing (no loss); derived noise costs a PRF term; the target is rank-3 module-LWE with 7 samples (ciphertext) and 4 secrets under one matrix (keys), not Kyber's 4 samples. No hardness estimate was run for 7 samples |
| q_D / 2^gamma | gamma >= 71 by a crude worst-case count over e1 ((15/16)^768 = 2^-71.5, arithmetic rechecked by the reviewer) | My calculation, not a published figure |
| (q_G + 1) N delta_HHK | delta_HHK <= 2^-163.86 in model M (section 3b): 2^-82.86 at q_G = 2^64, plus (q_G + 1)(q_P + q_G + N + 1) / 2^256 | Stehle 2026/3104 Theorem 2 (a December 2026 preprint; statement read, proof not checked by me) plus Lemma F (mine, unreviewed). Outside model M the term stays symbolic |
| Factor N | kept | 4 suffices only with a proved min-entropy of u of about 165 + log2(queries) bits; gamma >= 71 is far short |
| eps_PRF | SHAKE-256 expansion of coins and seeds | Standard, not quantified |
| Carol's 2^-20 | does not appear | Delivery only; puncturing is checked exactly, so false positives cost Alice nothing |
Pool-size dependence of Alice's bound: only the factor N = 2^17 on the decoding-failure term.
Sourced after the review: the Stehle bound is ePrint 2026/3104, which the review did not find.

## 5. Not covered
- Quantum random-oracle model (G1, G2 and the list search are classical arguments).
- Tree-derived seeds (adds a punctured-PRF hop; not written).
- A proved delta for adversarially chosen, key-dependent messages.
- Security of other senders' ciphertexts sent after Corr (none: the state is copied).
- Delivery against an adversary who sees Carol's ciphertext first (section 5.3 of the companion note).
- Independent review beyond the two terms audited in REVIEW_FOUR_SLOT.md.
- Review of Lemma F and section 3b; the same oracle treatment for the P4 reduction; a hardness estimate for the
  7-sample module-LWE instance once the reduction fixes the assumption.
