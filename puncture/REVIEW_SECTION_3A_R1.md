# Independent review: section 3a bound, four-slot puncturable KEM (`four-slot-review-r1`)

Reviewed revision: `ngzhengyu9797/pqc-research-archive` at `9b273da6431fd4023b8dfcaa4ffea1fed8c841cc`.
Brief read from `origin/main:puncture/REVIEW_BRIEF_R1.md`. No prior history used; the older
`puncture/REVIEW_FOUR_SLOT.md` was not relied on. Nothing in the repository was changed.
"Proof" below means `puncture/FOUR_SLOT_PROOF.md`; "code" means `puncture/proto/fourslot.c`.

## 1. Verdict

**Retain the inequality, narrow the statement.**

I found no invalid step in the derivation of the section 3a inequality (proof lines 183-187). Every hop that
is the authors' own (H1, the SHAKE128 programming, compression, G0 to G3, Lemma F4, Lemma G) I re-derived and
it holds. The inequality is, however, conditional and under-specified as written:

- It is conditional on Stehle 2026/3104, Theorem 2 (first claim), whose proof I did not verify.
- It holds only in model M (three independent random oracles, classical adversary).
- The two `Adv_LWE` terms in line 183 name no adversary and no resources (gap G1 below). They are advantages
  of two specific distinguishers that are much larger than the attacker.
- The \(2^{64}\) example (lines 191-192) evaluates only the statistical terms. Those figures are correct. It
  is not a numerical bound on the advantage, because no number is available for the computational term.

No finding changes any figure in the \(2^{64}\) example.

## 2. Gaps

Only G1 and G2 affect how the theorem may be stated. G3 to G6 are presentation defects with no effect.

### G1. The LWE terms are unquantified (statement gap)

- **First unsupported inference:** proof line 183, `2 [ Adv_LWE{3,3,4} + Adv_LWE{7,3,1} ]`, written without an
  adversary. Katsumata et al. Lemma 5.1 is an existence statement ("there exist B1 and B2"); the line drops it.
- **What the proof supports (lines 104-115, 165-177, 336-355):** for every classical adversary A with
  \(q_G, q_D, q_P\) queries there are distinguishers \(B_1\) (for LWE{3,3,4}) and \(B_2\) (for LWE{7,3,1}), each
  being A plus the G3 reduction plus the H3 or H4 wrapper.
- **Corrected statement:** line 183 should read
  \(2\,[\mathrm{Adv}^{LWE}_{3,3,4}(B_1) + \mathrm{Adv}^{LWE}_{7,3,1}(B_2)]\), with \(B_1, B_2\) running in the
  time of A plus generation and hashing of \(N-4\) pool keys, \(q_G\) four-slot encryptions, and tables for
  all oracle queries. Section 3d itself says its figures are subtotals, not a budget (lines 350-355).
- **Effect on the \(2^{64}\) example:** none on the printed figures. The example must not be read as a total:
  at \(q_G = 2^{64}\) the distinguishers do about \(2^{79}\) cycles of extra encryption and hold at least
  \(2^{74.6}\) bytes (line 351), and the proof gives no value for their advantage. The supported total is
  \(2[\ldots] + 2^{-97.86}\), with the bracket symbolic.

### G2. The decoding term rests on an unverified preprint (conditional result)

- **First unsupported inference:** proof line 274, "Stehle's Theorem 2, first claim ... applies". The
  application is correct (see section 3, V3); the theorem itself is taken on trust (proof lines 202-203, 423).
- **Corrected bound:** if the fixed-message failure probability of K-PKE-768 is \(\varepsilon\), the term in
  line 185 is \(8\,(q_G+1)\,\varepsilon\). With \(\varepsilon = 2^{-164.86}\) this is the printed
  \(4 \times 2^{-163.86}\).
- **Effect on the \(2^{64}\) example:** the term is \(2^{67}\varepsilon\). The printed \(2^{-97.86}\) stands
  exactly as long as \(\varepsilon = 2^{-164.86}\) does. Section 3a should say so next to the formula; today
  the caveat is only in sections 4 and 5.

### G3. `Adv(G2) <= p` is loose by a factor 2 (no effect on validity)

- **Location:** proof line 167. With advantage defined as \(|\Pr[b'=b] - 1/2|\) (line 36), the argument given
  yields \(\mathrm{Adv}(G2) \le p/2\).
- **Corrected bound (my inference):** the first line of 3a can be
  \([\mathrm{Adv}_{LWE\{3,3,4\}} + \mathrm{Adv}_{LWE\{7,3,1\}}]\), and \(q_G + 10(q_P+q_G+N) + 20\) can be halved.
- **Effect on the \(2^{64}\) example:** none at the printed precision (the halved terms total \(2^{-187.6}\)).

### G4. Dangling reference to `delta_HHK`

- **Location:** proof line 207 says the delta-correctness figure "is the quantity called delta_HHK in section
  3a". Section 3a contains no such quantity, and Lemma F4 does not use delta-correctness at all: it uses the
  fixed-message figure \(2^{-164.86}\) eight times (line 276). The number \(2^{-163.86}\) in line 185 is only
  \(2 \times 2^{-164.86}\) rewritten.
- **Effect:** none. It invites the wrong reading that line 185 is "4 keys times delta-correctness".

### G5. Pre-sampled tuples are stated as noise values, not as oracle output

- **Location:** proof lines 256-259. SHAKE256 returns a bit stream of any length; the lemma sets it "to T_t".
- **Repair (my inference, routine):** pre-sample the uniform output streams at nonces 0-9 and define T_t as
  their centred-binomial parse. The parse is exact, so nothing changes.
- **Effect:** none.

### G6. Section 3e over-claim (already in handoff note 1)

- **Location:** proof lines 402-403. Not part of the 3a inequality. I agree with the narrower reading in the
  brief. **Effect on the example:** none.

## 3. What I verified

Each item was re-derived or recomputed by me from the frozen files and primary sources.

**V1. Final assembly (lines 183-187).** The formula is exactly
\(|G0-G1| + \Pr[\mathrm{FAIL}] + 2\,\mathrm{Adv}_{P4} + q_G/2^{256}\) with section 2a, Lemma F4 and section
3c substituted, and \(Q \le q_P+q_G+N\). The constant 20 and the factor 10 are correct.

**V2. Numerical example (lines 191-192).** Recomputed in exact arithmetic at \(q_G=q_P=q_D=2^{64}\),
\(N=131072\):

| Term | Proof | Recomputed |
|---|---|---|
| Decoding failure | \(2^{-97.86}\) | \(2^{-97.86}\) |
| Oracle terms, total | \(2^{-126.0}\) | \(2^{-126.00}\) |
| 3b and 3c collision parts | \(2^{-127}\) each | \(2^{-127.0}\) each |
| Re-encryption guess | \(2^{-479.37}\) | \(2^{-479.37}\) |
| Lemma G exponents | 1086.75, 543.37 | 1086.7488, 543.3744 |

**V3. Factor-four bound, Lemma F4 (lines 253-278). Brief item 1.**
- *Coverage of adaptive failures.* A failure of bit \(k\) at slot \(j\) for message \(m\) is a failure of the
  same bit for \(b^{256}\), \(b=m_k\), under the same tuple: \(u\), the slots and \(s^T u\) do not depend on
  \(m\), and encode, compress and decode act per coefficient (code lines 82-90, 117-124). I also compiled and
  ran `test_witness.c` and `test_fourslot.c` against pq-crystals Kyber (AVX2): 20,000 trials, 20,480,000
  coefficients, 0 mismatches; all checks passed.
- *Single-key marginal.* The slot input \((\texttt{0x53}, h, u_t)\) is a function of (pool, \(T_t\)); Hs is
  an independent oracle there, so the selected index is uniform and independent of (pool, \(T_t\)). Each pool
  key has the K-PKE key marginal (uniform shared \(A\), fresh seed), and \(T_t\) is independent of the pool
  by construction. So \((A, s_I, e_I, r, e_1, e_{2,j})\) has the distribution of Stehle section 2.2, and
  \(b^{256}\) is fixed in advance. The first claim of Theorem 2 ("for every message", probability over KeyGen
  and Enc) is the right one; I read the statement and model in the primary text.
- *Adaptivity.* The witness events do not depend on the adversary, so no conditioning on its transcript,
  on Corr, or on which queries it reaches is needed. The only exception is coins equal to a used SHAKE256
  prefix, which is charged.
- *Count.* \(2 \times 4 \times (q_G+1)\) witnesses; \(8 \times 2^{-164.86} = 4 \times 2^{-163.86}\).

**V4. Oracle simulation and hops. Brief item 2.**
- *Seed exposure after Corr.* The four challenge seeds are erased before Corr is allowed (lines 34, 58);
  the other \(N-4\) are the reduction's own and consistent with the oracle table. G2's Dec uses no secret.
- *Raw SHAKE stream under planting.* Drawing the stream first and parsing it with the `fs_slots` rule (code
  lines 46-62) gives a uniform ordered distinct 4-tuple; binding it to the 993-byte input before A starts is
  consistent at every output length. Matrix (34-byte) and slot (993-byte) inputs do not collide.
- *Repeated Dec queries (3c step 2).* In G1, Dec never evaluates G at a point the adversary has not queried,
  so each query's transcript is independent of \(G(m'_i, h)\); the per-query bound and the union bound hold
  even when several queries decode to the same \(m'\).
- *Transfer of Lemma G to seeded encryption.* Correct: one coins-prefix event per Dec query, then fresh
  noise. Lemma G itself: I checked steps a to e, including the law of \(A^T d\) by a direct argument and the
  preimage sizes of Compress_10 by enumeration (767 of size 3, 257 of size 4, maximum spread 3).
- *G2 uniqueness.* Outside FAIL every slot key decodes an honest ciphertext to its message, so two listed
  messages cannot share a ciphertext, and G1 and G2 agree on every query, including altered \(v_j\) under
  \(u^*\) and queries after Corr.
- *G3 stopping rule.* \(\Pr[B\ \text{right}] = 1/2 + (p - \mathrm{hit}_1)/2\) is correct;
  \(\mathrm{hit}_1 \le q_G/2^{256}\) because \(m_0\) is unused when \(m_1\) is encrypted. Stopping at the
  first query of \(G(m_0,h)\) means the unknown coins are never needed.
- *H1.* Key and encryption noise share nonces 0-5 (code lines 13, 27, 68-70), so the five hidden prefixes
  must be replaced together, as the proof does. \((5Q+10)/2^{256}\) is correct.

**V5. LWE instances and hybrid. Brief item 3.**
- Katsumata et al. Definition 2.1, Figure 5 and Lemma 5.1 read in the primary text. With
  \(n=3, m=\bar m=1, N=4\) the two instances are LWE{3,3,4} and LWE{7,3,1}, as claimed.
- The lemma covers uncompressed ciphertexts and sampled noise. The bridges in section 2a (H1, programming of
  SHAKE128, compression as post-processing) are sound.
- The code matches: keys use `gen_matrix(.,0)`, encryption the transpose; `poly_tomont` is applied.
- \(\mathrm{Adv}\{3,3,4\} \le 4\,\mathrm{Adv}\{3,3,1\}\) is the standard key hybrid and holds because \(A\) is
  public.

**V6. Estimators, as evidence about the cost models only.**
- `security-estimates` at `75c2694`: re-run; all three rows give 183 / 181, 650 samples, block sizes 626 / 620.
- `lattice-estimator` at `67e4e7d`, SageMath 10.10: re-ran the sensitivity script for \(m=672\) and \(m=768\):
  \(2^{195.0}\) and \(2^{196.4}\), as tabulated. The default `m = params.n` behaviour is in the pinned source.
- These are modelled attack costs. They do not bound \(\mathrm{Adv}(B_1)\) or \(\mathrm{Adv}(B_2)\).

## 4. What I infer (not verified)

- The corrected forms in G1, G3 and G5 are my own and have had no second reader.
- That the AVX2 library routines compute exactly the mathematical Compress, Decode and centred-binomial maps
  is inferred from the passing tests and the upstream reference, not from an audit of the library.

## 5. Steps I could not verify, and why

1. **Stehle 2026/3104, proof of Theorems 1 and 2, the numerical evaluation, and the Lean formalisation.** Out
   of reach for this review; I read only the statement, section 2.2 and the surrounding text. The
   \(2^{-97.86}\) figure depends on it entirely (G2).
2. **Any value for the two LWE advantages.** No proved advantage function exists; section 3e is heuristic.
3. **Model M as a model of the prototype.** Independence of SHA3-512, SHAKE128 and SHAKE256, and of SHAKE at
   different input lengths, is an idealisation I accepted as the stated hypothesis.
4. **Full estimator reproduction.** I did not re-run the default `LWE.estimate` rows or the other 14 grid
   points; I compared the archived outputs with the proof's tables only.
5. **Benchmark figures in section 3d** (cycles per encryption, pool generation time). Not re-measured; only
   the arithmetic \(1568 \times 2^{64} = 2^{74.61}\) and \(2^{64} \times 2^{15} \approx 2^{79}\) was checked.
6. **Whether the section 1 experiment is the right security notion** for offline first messages, and the
   readings of Derler et al. and Cini et al. behind it. Outside the 3a inequality; not assessed.
7. **Quantum adversaries, tree-derived seeds, constant-time behaviour.** Not claimed by the proof; not reviewed.
