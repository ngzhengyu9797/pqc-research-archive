# Burn-on-attempt key pool: a puncturable KEM with no re-encryption and no decoding-failure term

Status: CANDIDATE, revision 2. One independent AI review (BURN_POOL_REVIEW.md) found no failing proof step and
no attack inside the game, and its corrections are applied below. No human cryptographer has reviewed it. The
review read ePrint 2021/844, 2023/007, 2018/199 and 2020/1548 in full; 2026/2442 and 2026/2201 only as
abstract and introduction. The bound on Adv_P4 is imported from FOUR_SLOT_PROOF.md and was not re-audited.
Prototype is not constant-time and not deployable.

## 1. Idea in one paragraph
The four-slot pool (FOUR_SLOT_PROOF.md) pays for chosen-ciphertext security the way ML-KEM does: the receiver
re-encrypts and compares, and the proof carries a decoding-failure term (about 2^-97.86 at 2^64 hash queries,
the weakest number in that bound). Both exist because a secret key answers many adversarial queries. In a pool
of independent keys that is avoidable: make EVERY decapsulation attempt, accepted or rejected, erase the four
slots it addresses. Then each secret key is used on at most one ciphertext in its whole life, a confirmation
hash limits what that one use reveals to one bit, and a challenge ciphertext depends on only four keys. So an
adversary with unlimited decapsulation queries learns at most 4 bits about the keys that matter, and a
reduction can guess them. Re-encryption, derandomised coins and the decoding-failure term all disappear.

## 2. Scheme BP (differences from the four-slot scheme in bold)
Parameters: ML-KEM-768 module arithmetic; N = 131,072; random oracles Hs, Hb, G; seed expander X.
- KGen: rho -> A. For i in [N]: seed_i (32 B) -> (s_i, e_i) = X(seed_i), t_i = A s_i + e_i.
  pk = (rho, t_1..t_N), h = digest(pk), sk = (seed_1..seed_N).
- Enc(pk): m random 32 B. **r, e1, e2_1..e2_4 from fresh randomness** (not from m).
  u = Compress(A^T r + e1). (d_u, i_1..i_4) = Hs(h, u), indices distinct.
  v_j = Compress(t_ij^T r + e2_j + Encode(m)). d_c = Hb(d_u, v_1..v_4). **(K, tag) = G(m, d_c)**.
  C = (u, v_1..v_4, tag). Output (C, K).
- Dec(sk, C): recompute (d_u, i_1..i_4), d_c. For each surviving slot j in order:
  m_j = Decode(v_j - s_ij^T u); (K_j, tag_j) = G(m_j, d_c); if tag_j = tag, remember K_j and stop.
  **Then erase seed_i1..seed_i4 unconditionally.** Return the remembered K_j, or REJECT. **No re-encryption.**
- Punc(sk, C): erase seed_i1..seed_i4.

## 3. Security game (stateful puncturable-KEM CCA)
Adversary gets pk and oracles: Dec(C) (runs Dec above, so it also punctures), Punc(C), one Challenge returning
(C*, K_b) with K_1 real and K_0 random, and Corr, which returns the current sk only after C* has been punctured
(by Punc(C*) or Dec(C*)) and returns nothing before the challenge. Dec(C*) returns accept/reject and the
matching slot index but not K, so the receiver's observable reaction to C* is given to the adversary. Erasure
is atomic and durable: state rollback, a crash before the erase persists, and concurrent decapsulation on
overlapping slots are excluded, and any of them allows key reuse and real key recovery. Single challenge.
Queries are unlimited in number, but at most N can ever touch key material. This differs from the Derler et al. game
only in that Dec cannot be called without puncturing, because the scheme has no such operation.

## 4. Theorem (classical ROM)
For any adversary making q_D Dec, q_P Punc, q_s Hs, q_b Hb, q_G G, q_X X queries,

    Adv_BP <= 16 * ( Adv_P4 + q_G / 2^256 )
              + (q_s + q_D + q_P) * 2^-H(u)               [challenge u guessed in advance]
              + ( (q_s+q_D+q_P+1)^2 + (q_b+q_D+1)^2 + (q_G+1)^2 ) / 2^257   [digest and tag collisions]
              + 4 q_D / 2^256                             [tag accepted without a G query]
              + 4 q_X / 2^256                             [challenge key seed guessed]

where Adv_P4 is the four-recipient shared-randomness CPA advantage already used in FOUR_SLOT_PROOF.md,
Adv_P4 <= Adv^MLWE_{3,3,4} + Adv^MLWE_{7,3,1}, and H(u) is the min-entropy of an honest compressed u
(estimated 543 bits there). There is NO term in the decoding-failure probability delta and no
re-encryption-guessing term. Failure rate affects reliability only.

## 5. Proof
Correction (2026-12-10, from the fresh AI review of `ibe/IBE_BURN.md`; mine, unreviewed). Two statements below
are too narrow, and one convention was missing.
- Dec(C*) is accepted through the challenger's own entry G(m*, d_c*), which the adversary need not have
  queried. So in G1 the unqueried-tag abort applies to Dec queries C != C* only (for those, d_c = d_c* forces
  the challenge body with tag != tag*, so the challenger's entry cannot match), and in G3 a use of an S* key
  exists when the query has a claimed message OR is C* itself. For C* the bit is "this slot decodes to m*";
  the answer (first surviving slot with bit 1, or reject) is a function of the at most four guessed bits, and
  erasure is unconditional. The count of four uses and the factor 16 are unchanged.
- Convention: Adv = |Pr[A = 1 | real K] - Pr[A = 1 | random K]|, and Adv_P4 likewise for its two cases. Under
  it each abort term in section 4 carries a factor 2 (it does not under |Pr[guess right] - 1/2|, where the
  first term halves instead). The written-out derivation with these changes is `ibe/IBE_BURN.md` section 3.2;
  it applies here with Adv_P4 and the seed term in place of the identity-based terms.

G0: the real game.

G1: abort if two distinct Hs inputs give the same d_u, two distinct Hb inputs the same d_c, two G queries with
the same d_c give the same tag, or a Dec query's tag equals G(m_j, d_c).tag for a pair the adversary never
queried. Probability at most the three collision/forgery terms. In G1 every Dec query (u, v, tag) has at most
one "claimed message" m_g (the unique G query (m_g, d_c) with that tag), and slot j accepts if and only if
Decode(v_j - s_ij^T u) = m_g. So each use of a secret key reveals at most one bit ("match" or "no match"); on a match
the returned key G(m_g, d_c).K is something the adversary already has.

G2: choose the challenge slot set S* (four distinct indices) at key generation and program Hs(h, u*) to it at
challenge time. Fails only if (h, u*) was already queried to Hs or submitted to Dec or Punc:
(q_s + q_D + q_P) 2^-H(u). Also in G2, replace the expansions of the S* seeds by fresh randomness; the seeds are
never output and X is a random oracle, so this costs 4 q_X/2^256, once, before any guessing.

Counting. Dec erases every slot it addresses, so each key in S* is used for decryption at most once in the
whole game, before or after the challenge. Hence at most 4 match bits ever depend on S* secret keys. All other
keys are known to a simulator that generated them, and Corr never needs S* seeds because C* must be punctured
first.

Let Q be the event that the adversary queries G(m*, .). Until Q, K* and tag* are uniform and independent of
everything else the adversary sees, so Adv in G2 is at most Pr[Q]. (A Dec query with body (u*, v*) and a
different tag, or with m_g = m*, is covered: the first is just another use of S* keys, the second implies Q.)

G3[beta], beta in {0,1}^4: as G2, but the k-th use of an S* key is answered with bit beta_k instead of being
computed. A use exists only when the query has a claimed message; otherwise the answer is "no match" and no
bit is consumed. Erasure is performed as in G2, so there are at most 4 uses for every beta. For fixed randomness let beta0 be the true bit string in G2 (zero-padded). G3[beta0] runs identically
to G2, so pointwise 1[Q in G2] <= sum_beta 1[Q in G3[beta]], hence Pr[Q in G2] <= sum over 16 values of
Pr[Q in G3[beta]].

In G3[beta] the S* secret keys are never used. Build a P4 adversary B: it receives A and four public vectors, places them at S*, generates all other keys
itself, picks random m0, m1, submits them, and embeds the returned (u*, v_1*..v_4*) as the challenge body with
random tag* and K*. B outputs 1 iff m1 appears in a G query. If b = 1 that is exactly Q; if b = 0, m1 is
independent of the view, probability at most q_G/2^256. So Pr[Q in G3[beta]] <= Adv_P4 + q_G/2^256. QED.

Why the tag is needed: with K = G(m, C) alone (no tag) one Dec answer lets the adversary test up to q_G
candidate messages offline, so one use can leak about log2(q_G) bits and the factor 16 becomes about q_G^4.

## 6. What the theorem buys (ML-KEM-768 arithmetic, Kyber AVX2 code, one pinned core)
Machine: cloud VM, "Intel Xeon Processor" (model string not reported), gcc, upstream AVX2 flags, 20,000
iterations, three runs, medians in rdtsc ticks. Sender caches the matrix and pool digest, as before.

| Operation | Cycles | vs ML-KEM-768 standard API |
|---|---|---|
| ML-KEM-768 encapsulation | 18,750 | 1.00x |
| ML-KEM-768 decapsulation | 20,800 | 1.00x |
| Four-slot (re-encrypting) sender | 12,250 | 0.65x |
| Four-slot (re-encrypting) receiver | 19,400 | 0.93x |
| BP sender | 14,300 | 0.76x |
| BP receiver, accept on first slot | 10,250 | 0.49x |
| BP receiver, worst case (bad tag, four slots tried) | 18,650 | 0.90x |

Tests: 5,000/5,000 agreements; 5,000/5,000 replays rejected; 5,000/5,000 decode with only the last slot alive;
5,000/5,000 one-bit modifications rejected with all four slots erased. Ciphertext 1,504 B (1,472 + 32 B tag).

Because delta is no longer a security parameter, compression can be pushed (computed with an exact convolution
script that reproduces 2^-165.2 for ML-KEM-768; not implemented, MLWE instance unchanged, eta = 2):

| d_u, d_v | Per-slot failure | Ciphertext, four slots + 32 B tag |
|---|---|---|
| 10, 4 (ML-KEM-768) | 2^-165.2 | 1,504 B |
| 10, 2 | 2^-57.6 | 1,248 B |
| 9, 3 | 2^-65.6 | 1,280 B |
| 9, 2 | 2^-30.2 | 1,152 B |

A failed slot is detected by the tag and the next surviving slot is tried, so with all four alive the failure
rate is roughly the fourth power (failures share r and e1, so not exactly independent).

## 7. Costs and limits
- Availability is worse than in the re-encrypting scheme, where a rejected ciphertext erases nothing. Anyone
  who sees an honest ciphertext in transit can kill it with one packet (same u, junk elsewhere) and no
  computation. Random packets exhaust the pool without any encapsulation: after k packets a fresh ciphertext
  has all four slots dead with probability about (1 - e^(-4k/N))^4, i.e. 16% at 32,768, 56% at 65,536 and
  93% at 131,072. The transport must authenticate or rate-limit senders.
- Erase must be atomic and durable. Snapshot restore, a crash between releasing K and persisting the erase, or
  two concurrent decapsulations reuse a key; without re-encryption each reuse is a plaintext-checking query
  and known attacks on Kyber-type keys then recover the secret.
- Prototype gaps: expanded key, m, K and tag are left on the stack; no domain byte separates G from the
  re-encrypting variant's hash; no Punc entry point; no locking or persistence.
- Stateful receiver, 144 MiB public pool, finite number of uses: same as the four-slot scheme.
- Security game has Dec always puncture. A deployment that decrypts without puncturing is outside the theorem.
- Classical ROM only; no quantum-random-oracle proof. Single challenge. Factor 16 is a proof artefact, no
  attack is known that uses the 4 bits.
- Timing reveals which slot matched; that is the same bit already counted, but no side-channel analysis exists.
- Hashing is now about half the receiver's time; a one-time MAC over the ciphertext (Xu-Mandal-Gong) would cut it.

## 8. Prior art found, and what is not claimed
- Confirmation-hash transform, CPA -> IND-1CCA / IND-qCCA with loss 2^q, no re-encryption:
  Huguenin-Dumittan and Vaudenay, ePrint 2021/844 (Eurocrypt 2022). Tighter 1CCA proofs: ePrint 2023/007.
- Encrypt-then-MAC variant, ML-KEM-EtM, IND-qCCA: Xu, Mandal, Gong, ePrint 2026/2442.
- Trading decryption failures for size in EPHEMERAL exchanges: Zhuang et al., ePrint 2026/2201.
- Bloom-filter KEMs and their CCA security via Fujisaki-Okamoto, including with non-negligible error:
  Derler et al. (J. Cryptology 2021); Cini et al., ePrint 2020/1548.
- One-time prekeys deleted after use: Signal PQXDH.
Not claimed: the transform, the pool, or the Bloom layout. Possibly new (not found in the searches): that
burn-on-attempt turns a STATIC, non-interactive Bloom pool of CPA keys into a puncturable KEM secure against
unbounded decapsulation queries with a constant loss (2^slots instead of 2^queries) and no dependence on delta.
The independent review calls it a corollary-level combination of 2021/844 (Corollary 1 with one query per key)
and 2023/007 with the Bloom layout, plus one small new observation: both of those theorems carry a +delta term,
and counting challenge-body queries as key uses removes it. Overlap with the bodies of the two 2026 papers is
not ruled out.

## 9. Lead under investigation: shrink the 144 MiB public pool (NOT proved, NOT implemented)
The proof in section 5 uses the slot keys only through a shared-randomness multi-recipient CPA game, and the
reduction fixes the challenge slots S* before key generation. So the N independent public keys could be
replaced by an identity-based scheme with identities 1..N: the public key becomes one master key (a few kB for
NTRU-lattice schemes of the Ducas-Lyubashevsky-Prest type) and the receiver stores N extracted user keys,
erasing four per attempt. Selective-identity CPA security would suffice, and the decoding-failure rate would
again not enter the bound. Bloom filter encryption from identity-based encryption is Derler et al.'s original
construction (pairings, CCA via Fujisaki-Okamoto), and lattice identity-based KEMs exist (e.g. ePrint
2026/1449), so only the combination with burn-on-attempt would be new. Open: a multi-identity shared-randomness
CPA lemma for the lattice scheme, concrete parameters, key-extraction cost for 131,072 identities, and a
different (NTRU-type) assumption than ML-KEM.

Update: the lemma and a heuristic parameter scan are in `ibe/IBE_BURN.md` (design study, unreviewed). Outcome: public
key about 2.9 kB, but about 240 MiB of receiver state, a 3.4 to 4.3 kB ciphertext and about 113 to 124 bits
of classical core-SVP at N = 1024.
