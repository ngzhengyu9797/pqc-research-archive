# Independent review of BURN_POOL.md (theorem §4, proof §5) and burn_enc / burn_dec

## Overall verdict: RETAIN, with a narrowed statement and a corrected bound

I found no attack on confidentiality inside the stated game and no step of the proof that fails.
The factor 16 and the absence of a decoding-failure term both survive. What needs changing:

- Three query-count terms are under-counted (Punc and game-internal hash calls). Cosmetic.
- The game in §3 is under-specified in three places (Corr before the challenge, atomicity of erase, outcome of the receiver's own processing of C*). All three can be fixed without changing the constant.
- The claim rests on two facts imported from FOUR_SLOT_PROOF.md that I could not see: the bound on Adv_P4 and H(u) = 543 bits.
- The result is a short extension of Huguenin-Dumittan–Vaudenay / Jiang–Ma–Zhang rather than a new technique (item 8).

Corrected bound (q_P = Punc queries; "+1" terms are the challenge's own hash calls):

    Adv_BP <= 16 * ( Adv_P4 + q_G / 2^256 )
              + (q_s + q_D + q_P) * 2^-H(u)
              + ( (q_s + q_D + q_P + 1)^2 + (q_b + q_D + 1)^2 + (q_G + 1)^2 ) / 2^257
              + 4 q_D / 2^256
              + 4 q_X / 2^256

Numerically identical to the stated bound for any realistic parameters. It is for one challenge; for q_C challenges a standard hybrid multiplies the first line by q_C.

## How to read this report

- **Verified** = I re-derived the step myself from the text of §2–§5, or checked it against the source, or recomputed it.
- **Inferred** = I believe it but it depends on something I could not see or run.
- Not available to me: FOUR_SLOT_PROOF.md, fourslot.h, the test harness, the benchmark machine. The prototype was read, not compiled or run.

## Item 1 — Game G1: one claimed message, one bit per key use. Verdict: HOLDS (wording to tighten)

Verified:
- After the G-tag-collision abort, a given (d_c, tag) has at most one adversary G query (m_g, d_c). After the forgery abort, slot j accepts iff Decode(v_j − s^T u) = m_g. The only G point with a known tag that the adversary did not query is (m*, d_c*); using it needs body (u*, v*) and tag*, which is C* itself and is rejected by rule. A query with the challenge body and tag ≠ tag* is rejected by a correctly decoding slot in both the real game and the G1 form.
- Trying up to four slots in order: the oracle output is accept/reject, so a query leaks at most one bit in the game as written. If the slot index or timing is also revealed, a query that uses k keys has k+1 outcomes ≤ 2^k. Either way the leak is at most one bit per key *use*, which is what §5 counts.
- Partial overlap with S*: a query (u', v', tag) with u' ≠ u* whose slot set contains i ∈ S* applies s_i once to adversarial (u', v'_j') at whatever position i has in that query, then erases it. This is a genuine chosen-ciphertext probe (it can test e.g. "is one chosen coefficient of s_i equal to 2"), but it is one bit, and that slot is then dead for C* too. Finding such u' costs about N/4 = 2^15 Hs evaluations per targeted slot, so the adversary can always spend all four probes. Nothing more is available.
- A body can be used once: same u means same slots, which are all erased after the first query, so a second tag against the same body touches no key.

Wording issues, not errors:
- "exactly one bit" should be "at most one bit"; a query whose tag has no matching G query reveals nothing.
- First loose inference: the forgery term is stated for "a pair the adversary never queried", and the collision terms use q_s, q_b, q_G. Dec, Punc and the challenge also call Hs/Hb/G. See corrected bound.

## Item 2 — G2 and the count of 4 bits. Verdict: HOLDS (one missing term)

Verified:
- Queries before the challenge: S* is fixed at key generation and is independent of the adversary's view until Hs(h, u*) is programmed, so pre-challenge uses of S* keys are well defined and count toward the same budget of 4. They can only reduce the number of live challenge slots.
- Challenge body with a different tag: uses every live S* key once, then erases all four. Total uses of S* keys over the whole game is still ≤ 4 because every use is followed by erasure of that key in the same oracle call.
- Corr after puncturing: Punc(C*) or any Dec on u* erases all of S*; Corr then returns only seeds the simulator generated itself. Slots are independent, so those seeds carry no information about S* keys.
- Gap: the abort probability omits Punc. Punc(C) also evaluates Hs(h, u), so the term is (q_s + q_D + q_P)·2^-H(u).
- Under-specified: Corr *before* the challenge. The proof needs it to return ⊥ (otherwise the adversary holds every seed and wins trivially). §3 should say so.

Inferred: H(u) ≈ 543 bits is taken from the other document. Any value above ~200 bits makes the term irrelevant.

## Item 3 — Guessing step and the factor 16. Verdict: HOLDS

Verified:
- The pointwise inequality is valid for adaptive adversaries. Fix all coins and both oracle tables. Let β0 be the bit string actually produced in G2. By induction over queries, G3[β0] gives the adversary the same answers as G2, so its queries are the same and Q occurs in one iff it occurs in the other. Hence 1[Q in G2] ≤ Σ_β 1[Q in G3[β]] and Pr[Q in G2] ≤ 16·max_β Pr[Q in G3[β]]. This is the same argument as Corollary 1 of ePrint 2021/844.
- Erasure is still performed in G3[β], so the number of uses stays ≤ 4 for wrong β as well.
- 16 also covers the variant where the oracle reveals which slot matched.

Two small repairs:
- G3[β] must say what a "use" is when the tag has no claimed message: answer "no match" without consuming a β bit. Otherwise "match" has no key to return.
- The seed-replacement hop (4 q_X / 2^256) is written inside G3[β], which as written would multiply it by 16. It can be done in G2 before guessing, because S* seeds are never output and X is a random oracle; the stated un-multiplied term is then correct.

## Item 4 — Reduction to Adv_P4. Verdict: HOLDS for the reduction; the bound on Adv_P4 itself is unverified

Verified, oracle by oracle, that B needs no S* secret key:
- Hs, Hb, G, X: lazy sampling; Hs(h, u*) programmed to (fresh d_u, S*).
- Dec: non-S* slots decrypted with keys B generated; S* slots answered from β; erase bookkeeping is public.
- Punc: bookkeeping only. Corr: only after S* is erased, returns B's own seeds.
- Challenge: B embeds (u*, v*_1..4) with random tag* and K*. This is identical to the real G3[β] until G(m*, d_c*) is queried, because in the G1 form the Dec oracle never evaluates G itself.
- b = 0 case: m1 is independent of the view, so q_G / 2^256 is right.
- Seeds through X: S* public vectors come from the P4 instance with no seeds; the adversary can notice only by querying X on one of four hidden 256-bit seeds.

Inferred / not verified:
- That P4 as defined in FOUR_SLOT_PROOF.md is an IND-CPA game with adversary-chosen messages, one shared r, independent e2_j, and compressed outputs. B needs exactly that.
- Adv_P4 ≤ Adv^MLWE_{3,3,4} + Adv^MLWE_{7,3,1}. The shape is plausible (four keys under one A; then 3 + 4 = 7 samples under secret r). If "MLWE_{3,3,4}" is the single-secret assumption, a hybrid over the four keys costs a factor 4 on that term.
- B's running time includes generating 2^17 keys.

## Item 5 — Is the decoding-failure term really absent? Verdict: HOLDS

Verified:
- In 2021/844 Theorem 1 (and 2023/007 Theorem 4.1) the "+δ" comes from exactly one step: making the oracle return ⊥ on queries that reuse the challenge body ct0* with another tag. That is wrong only when ct0* decrypts incorrectly.
- BURN_POOL does not make that step. It treats such a query as ordinary uses of S* keys and guesses the answers, so nothing has to be bounded by δ. Q is defined by the *encrypted* m*, not the decrypted one, so a failing slot does not disturb the reduction.
- No other step uses correctness. Key generation, the P4 instance and the hash aborts are independent of δ.
- I recomputed the failure table in §6 with an independent exact-convolution script: 2^-165.2, 2^-57.6, 2^-65.6, 2^-30.2. All four match.

Caveat tied to item 6: at 2^-30 per slot, failures become observable events about honest ciphertexts. The game currently hides that for C*.

## Item 6 — Is the game meaningful? Verdict: GAP (fixable; no hidden confidentiality attack found)

1. **Outcome of the receiver's processing of C* is hidden.** Dec(C*) returns REJECT, so the adversary never learns whether, or at which slot, the real receiver decoded C*. In deployment this is visible (timing, protocol reaction) and depends on r, e1, e2 and the S* keys. With pushed compression it is not a negligible event. Fix: let Dec(C*) return accept/reject and the slot index but not K. The proof goes through unchanged with factor 16, because these are again uses of S* keys, each key still used once, and B answers them from β. Zhuang et al. (2026/2201) formalise this kind of failure leakage for ephemeral keys; I only saw their abstract and introduction.
2. **Atomic, durable erase is assumed.** The one-use count is the whole proof. Anything that lets a slot key be used twice is outside the theorem and is a real attack, not a proof artefact: restoring a VM or database snapshot, a crash between releasing K and persisting the erase, or two concurrent decapsulations on overlapping slots. With repeated use and no re-encryption, each query is a plaintext-checking query, and known key-mismatch attacks on Kyber-type keys recover a secret in roughly thousands of queries (figure recalled from the literature, not rechecked). Rollback of an entire pool re-exposes every slot at once.
3. **Corr before Challenge** must be ⊥ (item 2).
4. **Dec always punctures.** This is weaker than the Derler et al. game, where Dec′ does not puncture, but it matches the only operation the scheme has, and §7 says so. Fair.
5. **"Unbounded decapsulation queries" is bounded by the pool.** Every query that touches a key kills at least one of N = 2^17 slots, so at most N queries are ever answered with key material. The constant loss is a consequence of each key seeing at most one query, i.e. IND-1CCA per key.
6. **Single challenge, single pool.** Multi-challenge costs a factor q_C by hybrid.
7. **Availability is not modelled, and it is worse than §7 states.** In the re-encrypting variant a rejected ciphertext erases nothing (fourslot.c line 127). In BP anyone who sees an honest C in transit can kill it with one packet (same u, junk elsewhere), with no computation. Blind exhaustion needs no encapsulations: after k random packets a fresh honest ciphertext has all four slots dead with probability about (1 − e^{−4k/N})^4, i.e. 16% at k = 32,768, 56% at 65,536, 93% at 131,072.

## Item 7 — Does burn_enc / burn_dec match §2? Verdict: HOLDS for the algorithm; gaps as an implementation of "erase"

Verified by reading (not compiled; fourslot.h missing):
- Hs: one SHAKE128 over 0x42 ‖ h ‖ u; first 32 bytes are d_u, then 3-byte chunks masked to 17 bits with duplicate rejection. Uniform distinct indices for N = 2^17.
- Hb: SHAKE128(0x43 ‖ d_u ‖ v_1..v_4). G: SHA3-512(m ‖ d_c) split into K and tag.
- burn_enc: u from the compressed bytes, four v_j with independent e2_j and shared r, tag appended. No derandomisation from m.
- burn_dec: skips dead slots, tries live ones in order, stops at first tag match, then erases all four seeds and alive flags unconditionally. No re-encryption.

Differences and weaknesses:
- m and coins are caller-supplied; "fresh randomness" is the caller's responsibility. r, e1, e2 are expanded from one 32-byte seed, which is fine in the ROM.
- No Punc function for the burn variant; only burn_slots_pub exposes the indices.
- Erase is incomplete: the expanded secret s, the decoded m, Kc and the computed tag stay on the stack. For a scheme whose proof is "the key is gone", derived key material must be wiped too.
- No locking and no persistence, so the atomic-erase assumption of item 6 is not implemented.
- G for the burn variant and G for the re-encrypting variant are the same SHA3-512 on 64-byte inputs with no domain separation. Using one pool with both fs_dec and burn_dec is outside the theorem.
- memcmp on the tag and the early exit leak which slot matched. That is within the 4 counted bits, as §7 says.
- K is left uninitialised on reject.
- SHAKE128 outputs give at most 128-bit collision resistance, consistent with the q^2/2^257 terms.

## Item 8 — Novelty. Verdict: apparently not published as stated; close to a direct corollary of known results

What I read:

| Paper | Obtained | Read |
|---|---|---|
| ePrint 2021/844, Huguenin-Dumittan, Vaudenay | full PDF | §1–§3 and discussion closely (T_CH, Theorem 1, Corollary 1, key-reuse remarks); TLS 1.3 proofs skimmed |
| ePrint 2023/007, Jiang, Ma, Zhang | full PDF | introduction, theorem statements, §5 tightness closely; QROM proofs skimmed |
| Derler et al., Bloom Filter Encryption (ePrint 2018/199) | full PDF | definitions, security game (Fig. 2), CCA transform statement; constructions skimmed |
| ePrint 2020/1548, Cini et al. | full PDF | BFKEM section (definitions, game, properties); first half skimmed |
| ePrint 2026/2442, Xu, Mandal, Gong | abstract and introduction excerpt only | — |
| ePrint 2026/2201, Zhuang et al. | abstract and introduction excerpt only | — |

The two 2026 PDFs sit behind a human-verification page on eprint.iacr.org and are not in the Internet Archive. I did not download them through that check.

Assessment:
- The transform is T_CH of 2021/844 (tag = hash of plaintext and ciphertext, no re-encryption), with key and tag taken from one hash call bound to the ciphertext digest.
- The guessing argument and the loss 2^q are Corollary 1 of 2021/844 with q = 1 per key and four keys, giving 2^4. 2023/007 already embeds an IND-CPA instance without loss and notes the extension to constant q. Its "unavoidable O(1/q)" result is the generic q_G / 2^256 search term, which BP has, so there is no conflict.
- The Bloom layout and the puncturing game are Derler et al.; Cini et al. reach CCA through Fujisaki–Okamoto and must handle the correctness error explicitly. Neither paper, in the parts I read, uses per-slot one-time CPA keys with erase-on-attempt.
- 2021/844 itself points at the idea: it notes forward-secure designs "discard key pairs after one use" and that IND-1CCA suffices there, and warns that the risk is static-key reuse.
- What I did not find stated anywhere: (a) composing these into a static, non-interactive pool with erase on every attempt, giving loss 2^slots independent of the number of queries; (b) a bound with no δ term. Point (b) is a real, if small, difference: both 2021/844 Theorem 1 and 2023/007 Theorem 4.1 carry +δ, and the route here (count challenge-body queries as key uses and guess them) removes it.
- From the abstracts, 2026/2442 gets IND-qCCA from a new bounded plaintext-checking assumption and a MAC; 2026/2201 trades failures for size for ephemeral keys with a dedicated failure-leakage notion. Neither abstract describes a static pool or puncturing. I cannot rule out overlap in their bodies.

Conclusion: not already published in the four papers read in full; best described as a short corollary-level combination of 2021/844 + 2023/007 with the Bloom-filter layout, plus a minor new observation about δ. The wording in §8 of BURN_POOL.md ("possibly new … may well be a corollary of 2021/844") is accurate and should stay that cautious until the two 2026 papers are read in full.

## Concrete attacks found

- Inside the game: none.
- Outside the game, real: key reuse through state rollback, crash before durable erase, or concurrent decapsulation (item 6.2).
- Outside the game, availability: one-packet targeted kill of an in-transit ciphertext, and computation-free pool exhaustion (item 6.7).

## Recommended changes to BURN_POOL.md

1. Replace the bound with the corrected one above and state "single challenge".
2. In §3: Corr returns ⊥ before the challenge and before C* is punctured; Dec(C*) returns accept/reject and slot index; erase is atomic and durable, and rollback or concurrent use is excluded.
3. In §5: define a "use" only when a claimed message exists; move the seed-replacement hop before the guessing step.
4. In §7: state the one-packet kill and the rollback hazard explicitly; say that "unlimited queries" means at most N effective queries.
5. In the prototype: wipe s, m, Kc and tag; add a domain byte to G; add a Punc entry point.
