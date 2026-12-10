# Four-slot pool KEM: classical random-oracle argument for Alice's secrecy

Status: PROOF WRITTEN BY ME, UNREVIEWED. Classical random-oracle model only. Independent-seed version.
Companion to OFFLINE_FIRST_MESSAGE.md section 5. Nothing implemented.
Sources read for this note: Derler et al. (ePrint 2018/199) Definitions 2-9, Fig. 2-3, Theorem 3 and its proof;
Cini et al. (ePrint 2020/1548) Definitions 13-18, Fig. 12, 14, 15, Theorem 10 and Appendix B.4;
Alwen et al. (ePrint 2022/1046) Fig. 2, section 3 intro. NOT read: Katsumata et al. (ePrint 2020/1107), whose
multi-recipient Kyber result the bound ends in; I rely on Alwen et al.'s description of it.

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

## 4. Terms
| Term | Value | Status |
|---|---|---|
| Adv_P4 | Multi-recipient Kyber768, 4 recipients, no corruptions; reduces to module-LWE | Published (Katsumata et al.), not re-read by me |
| q_D / 2^gamma | gamma >= 71 by a crude worst-case count over e1 (768 coefficients, each bucket holds mass <= 15/16); expected far larger on average over r | My calculation, not a published figure |
| (q_G + 1) N delta | with delta = 2^-164.86: q_G x 2^-147.9. At q_G = 2^64: 2^-83.9. At 2^100: 2^-47.9 | delta as a maximum over key-dependent messages is the ML-KEM design estimate; Stehle's proved bound is for key-independent messages. A factor 4 instead of N looks plausible but I could not prove it |
| Carol's 2^-20 | does not appear | Delivery only; puncturing is checked exactly, so false positives cost Alice nothing |
Pool-size dependence of Alice's bound: only the factor N = 2^17 on the decoding-failure term.

## 5. Not covered
- Quantum random-oracle model (G1, G2 and the list search are classical arguments).
- Tree-derived seeds (adds a punctured-PRF hop; not written).
- A proved delta for adversarially chosen, key-dependent messages.
- Security of other senders' ciphertexts sent after Corr (none: the state is copied).
- Delivery against an adversary who sees Carol's ciphertext first (section 5.3 of the companion note).
- Independent review. I checked each hop once; no second reader.
