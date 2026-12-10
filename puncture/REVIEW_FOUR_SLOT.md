# Review of the four-slot construction: Adv_P4 and the decoding-failure term

Reviewed: `puncture/FOUR_SLOT_PROOF.md` sections 0–3 (repo `ngzhengyu9797/pqc-research-archive`, commit `62cdd43`),
`puncture/proto/fourslot.c`, `fourslot.h`; `OFFLINE_FIRST_MESSAGE.md` section 5 for context. Read-only; nothing changed.

Marking used throughout: **[S]** = read in the cited source. **[R]** = reviewer's own inference or calculation, not published.

## Verdict

| Item | Disposition | Result |
|---|---|---|
| 1. `Adv_P4` | (b) unsupported inference | No theorem in Katsumata et al. covers the algorithm as implemented. Their Lemma 5.1 covers an uncompressed scheme with truly random noise. Three bridging steps are missing; all three are routine, but they are mine, not published, and two add terms. `Adv_P4` stays symbolic. The way section 2 *uses* P4 is sound. |
| 2. `(q_G+1) N delta` | (b) unsupported inference | The shape `(q_G+1)·N·δ` is a valid union bound **if** δ is the Hofheinz–Hövelmanns–Kiltz (HHK) correctness parameter of the single-key scheme and the encryption noise is treated as truly random. The value `2^-164.86` is not a proved value of that δ; it is a heuristic estimate, and FIPS 203 defines its figure for a uniformly random message. δ stays symbolic. Factor 4 instead of N is provable only with an extra collision term that the proof's γ ≥ 71 does not make small. |

Security claim that can accompany the benchmark: the classical-ROM bound of section 3 with `Adv_P4` and `δ` both symbolic
(statement in section 3 below). The numeric rows of the proof's section 4 table (`2^-83.9` at `q_G = 2^64`, etc.) are heuristic estimates, not proved bounds.

Sources obtained and read (full versions; eprint.iacr.org served a Cloudflare challenge, so ePrint PDFs were taken from web.archive.org copies):
Katsumata–Kwiatkowski–Pintore–Prest, ePrint 2020/1107 (42 pp.); Kyber round-1 paper ePrint 2017/634 and Kyber round-3 specification (4 Aug 2021);
FIPS 203; Hofheinz–Hövelmanns–Kiltz, ePrint 2017/604; Almeida et al., "Formally verifying Kyber Episode V", ePrint 2024/843;
`pq-crystals/security-estimates` (commit `75c2694`). Decryption-failure attack papers (D'Anvers et al., ePrint 2018/1089, 2019/1399, 2021/193): abstracts only; nothing below relies on them.

---

## 1. Item 1 — `Adv_P4`

### 1.1 What Katsumata et al. state [S]

- **Def. 3.1 (pp. 7–8), decomposable mPKE.** `mSetup → pp`; `mGen(pp) → (pk, sk)` per recipient; `mEnc` splits into `ct0 = mEnc^i(pp; r0)` (public-key independent) and `ĉt_i = mEnc^d(pp, pk_i, M; r0, r_i)`; `mExt`, `mDec`. One message M for all recipients.
- **Def. 3.4 + Fig. 1 (p. 8), IND-CPA.** The adversary receives `pp` and all N public keys, then outputs `M_0, M_1`, receives `mEnc(pp, (pk_i), M_b)`, guesses b. Advantage `|Pr[win] − 1/2|`. **Remark 3.5 (p. 8):** no insider corruptions.
- **Fig. 5, Algorithms 1–6 (p. 16).** `pp = A` uniform; `mGen`: `S ← D_s`, `E ← D_e`, `B = AS + E`; `r0 = (R, E')`, `U = RA + E'`; `r_i = E''_i ← D_e` sampled independently per recipient; `V_i = R·B_i + E''_i + Encode(M)`. **No compression of U or V_i appears in Fig. 5.**
- **Lemma 5.1 (p. 15, proof p. 16).** For the scheme of Fig. 5 and any classical or quantum adversary:
  `Adv^IND-CPA_mPKE,N(A) ≤ Adv^LWE_{n,n,Nm}(B1) + Adv^LWE_{(n+Nm),n,m̄}(B2)`.
  First term: the N public keys are replaced by uniform. Second term: `(U, V_1..V_N)` is replaced by uniform, an LWE instance with secret R and `n + Nm` samples.
- **Theorem 4.1 (p. 11).** Classical ROM, for the mKEM of Fig. 3 built from a δ-correct, γ-spread decomposable mPKE:
  `Adv^IND-CCA_mKEM,N ≤ 2·Adv^IND-CPA_mPKE,N + (2q_G + q_D + 2)δ + q_D·2^-γ + (q_G + q_H)/|M| + q'_H·N·2^-ℓ`. Theorem 4.2 is the QROM version.
- **Section 6.2 (pp. 21–22), Kyber instantiation.** Described in prose: "A widespread trick is for ĉt_i to drop the least significant bits of V_i". The authors "tweaked" the NIST schemes, fix A as a public parameter (Remark 6.1, p. 22: this "has no impact on their concrete security analysis"), and state "we do not claim to achieve any security notion besides those proven in this document". Table 1 gives Kyber768 sizes `|ct0| = 960`, `|ĉt_i| = 128` bytes. **No lemma or theorem is stated for the compressed Kyber instantiation, and no concrete Module-LWE parameters or hardness estimate are given for it.**

### 1.2 Which theorem is relevant [R]

The proof does not use Theorem 4.1. Its game (puncturing, corruption, slots chosen by `Hs`, explicit rejection, K taken from `G(m, h)`) is not the mKEM game of Def. 3.8–3.10, and section 3 runs its own Fujisaki–Okamoto argument. What the proof needs from the paper is only the IND-CPA game of Def. 3.4 with N = 4 and a bound on it, i.e. **Lemma 5.1**. Theorem 4.2 gives no QROM statement for this construction.

### 1.3 Hypotheses of Lemma 5.1 against the algorithm as written and as implemented

| # | Hypothesis of Lemma 5.1 / Def. 3.4 [S] | Four-slot algorithm (`fourslot.c`) | Status |
|---|---|---|---|
| 1 | Decomposable: `ct0` independent of public keys; `ĉt_i` from `(pk_i, M, r0, r_i)` | `u` from `(A, sp, ep)` only; `v_j` from `(t_ij, sp, e2_j, m)` (`enc_det`, lines 65–92) | Satisfied |
| 2 | One message to all recipients | `poly_frommsg(&k, m)` once, added to every `v_j` | Satisfied |
| 3 | Shared `pp = A`, uniform; per-recipient `B_i = A·S_i + E_i`, independent `S_i, E_i` | One `rho`, `A = XOF(rho)`; each key from its own 32-byte seed (`fs_pool_gen`, lines 18–35) | Satisfied up to two idealisations: A is XOF output from a public seed (same as Kyber); `(s_i, e_i)` are SHAKE-256 expansions of a seed, not true samples. The second costs a PRF term (step B2 below). Shared A itself is exactly Fig. 5 / Remark 6.1 |
| 4 | `r0 = (R, E')` and each `E''_i` sampled independently from `D_s`, `D_e` | All derived from one 32-byte `coins`: `sp` at PRF nonces 0–2, `ep` at 3–5, `e2_0..e2_3` at 6–9 | **Not satisfied as stated.** Independent only computationally, under PRF security of SHAKE-256 keyed by `coins`. Nonces are distinct, so the step is standard, but it is an extra term |
| 5 | Ciphertext is `(U, V_i)` over `R_q`, uncompressed | `u` compressed to 10 bits, each `v_j` to 4 bits | **Not satisfied.** Fig. 5 has no compression; section 6.2 mentions bit-dropping of `V_i` only in prose and never compression of U. Bridged by step B1 below |
| 6 | Game: adversary sees all N keys, picks `M_0, M_1`, no corruption | P4 as defined in section 2 of the proof | Satisfied with N = 4 |
| 7 | Assumption `LWE_{n,n,Nm}` and `LWE_{(n+Nm),n,m̄}` | For Kyber768, N = 4: rank-3 Module-LWE with 4 independent secrets under one A (keys), and rank-3 Module-LWE with **7** module samples (3 for u, 4 for the v_j) | **Differs from Kyber's stated assumption.** Kyber's IND-CPA theorem uses `MLWE_{k+1,k,η}`, i.e. 4 samples (Kyber paper, Theorem 2). The proof's table says "reduces to module-LWE" without stating that the ciphertext instance has 7 samples and the key instance 4 secrets |
| 8 | Parameter set | Kyber768: `KYBER_K = 3`, η1 = η2 = 2, q = 3329, t uncompressed (1152 B), `d_u = 10`, `d_v = 4` | Sizes match Table 1 (960 + 128). The paper states no noise parameters for its Kyber variant, so nothing further can be matched |
| 9 | Model | Lemma 5.1 holds for classical and quantum adversaries | Satisfied for this term. The surrounding proof is classical ROM only |
| 10 | Loss in N | None multiplicative; N enters only through the LWE dimensions | Satisfied; with N = 4 the dimensions are those in row 7 |

### 1.4 First unsupported inference

Quoted from the proof, section 4 table:

> `Adv_P4 | Multi-recipient Kyber768, 4 recipients, no corruptions; reduces to module-LWE | Published (Katsumata et al.), not re-read by me`

"Published" is not correct for this algorithm. What is published is Lemma 5.1 for the uncompressed Fig. 5 scheme with independent true randomness. Rows 4, 5 and 7 above are not covered by any statement in the paper.

What is needed to support it (all [R]; I believe each is routine, none is in the paper):

- **B1, compression.** `(Compress(u), Compress(v_j))` is a deterministic public function of the uncompressed `(u, v_j)`, because `v_j` is computed from `sp`, not from the compressed `u`. An adversary against the compressed scheme therefore gives one against the uncompressed scheme with the same advantage. No loss.
- **B2, derived randomness.** Replace the SHAKE-256 expansions of `coins` (challenge) and of the four challenge seeds (keys) by true centred-binomial samples. Cost: `Adv_PRF` for SHAKE-256 with 10 outputs under `coins`, plus 4 key-generation PRF terms.
- **B3, assumption.** State the target as Module-LWE rank 3, η = 2, q = 3329 with 7 samples, plus the 4-secret key instance (or 4× the single-secret advantage by a hybrid). I did not run a hardness estimate for 7 samples versus Kyber's 4 and make no claim about its size.

With B1–B3: `Adv_P4 ≤ Adv_MLWE(3; 4 secrets) + Adv_MLWE(3; 7 samples) + ε_PRF`. This inequality is my inference and is not a published theorem; hence the term stays symbolic.

### 1.5 Does section 2 use P4 in a way the game provides? [R]

Yes. I checked each step against Def. 3.4:

- B receives `rho` and four keys before choosing `m_0, m_1`: allowed.
- B obtains one challenge on fresh randomness and no corruption of the four challenge keys: this is exactly the game. `Corr` is only allowed once `C*` is in L, at which point the four planted seeds are erased in the real game too.
- B never needs a planted secret: section 2 has no Dec oracle, and in section 3 Dec is simulated without secrets (G2).
- Programming `Hs(u*, h) := I*` is consistent: `u*` is known before A starts and h is fixed after planting. The ordered pairing (key `t*_j` at slot `I*_j`, noise `e2_j`) matches `enc_det`.
- The "identically distributed keys" claim requires P4's keys to be generated as the pool's are (from 32-byte seeds); see B2.

---

## 2. Item 2 — `(q_G + 1) N delta`

### 2.1 What the published figure is a probability over

- **HHK, section 2.1 (p. 7) [S].** δ-correctness: `E[max_m Pr[Dec(sk, Enc(pk, m)) ≠ m]] ≤ δ`, expectation over keys, probability over encryption coins. HHK note that this is equivalent to a game in which the adversary is given **both pk and sk** before choosing m. The ROM version (p. 8) lets δ depend on the number of oracle queries. **Theorem 3.1 (p. 10):** the derandomised scheme has correctness `q_G·δ`.
- **Kyber paper (ePrint 2017/634), section 2.1 and Theorem 1 (p. 5) [S].** Adopts the HHK definition. Theorem 1 defines
  `δ = Pr[‖e^T r + e2 + c_v − s^T e1 + c_t^T r − s^T c_u‖_∞ ≥ ⌈q/4⌋]` where `c_t, c_u, c_v` are drawn from the rounding-error distribution **of a uniformly random input**, and concludes "(1−δ)-correct". The proof justifies this substitution by "y is pseudo-random based on the hardness of Module-LWE". So the stated δ is a single probability over keys, coins and idealised independent rounding errors; it contains no maximum over m, and the step to the HHK definition rests on a computational assumption inside a statistical statement.
- **Kyber round-3 specification [S].** Table gives `2^-164` for Kyber768, computed by the `Kyber.py` script. Section 5.5 discusses an attacker searching messages for failures and states that the failure probability depends on the secret key.
- **FIPS 203, section 3.2 (p. 24) [S].** The decapsulation failure probability is defined over (1) a random key pair, (2) `ML-KEM.Encaps(ek)` with a **uniformly random m**, (3) decapsulation, "under the heuristic assumption" that the hash functions behave as random functions. ML-KEM-768: `2^-164.8`. This is an average over messages, not a maximum, and FIPS 203 states no theorem.
- **Almeida et al. 2024/843, section 4.2 (pp. 10–12) and Theorem 5 [S].** Their correctness adversary receives pk and sk and picks m. They prove (machine-checked) only that the failure probability is at most that of a `CorrectnessBound` experiment in which `c_v` is replaced by its worst case 104, i.e. threshold `q/4 − 1 − 104`. They state that the link between this and the script's number "is, so far, heuristic", because the script treats compression errors "as if the compressed values come from a uniform distribution", and that "a formal proof that justifies the heuristic bound has not been given in the literature". Theorem 5: the FO KEM is `(δ + ε_kg + ε_enc)`-correct, where the ε are PRF terms for derandomisation. I found no numeric value for their proved δ in the paper.
- **The script [R, ran it].** `Kyber_failure.py` convolves the binomial laws with rounding-error laws of uniform inputs and takes a tail at `q/4`, times 256 coefficients. For Kyber768 it returned `2^-165.2` at commit `75c2694`. The proof's `2^-164.86` matches neither this nor FIPS 203's `2^-164.8` exactly; its origin is not stated in the proof.

Answer to the question asked:

- **Messages chosen with knowledge of pk or of sk:** the HHK definition covers both, and HHK Theorem 3.1 / Almeida Theorem 1 give the `q_G·δ` (resp. `(q_G+1)δ`) accounting for an adversary that picks m adaptively. These are theorems about a δ in that definition.
- **A proved numeric δ for ML-KEM-768 in that definition:** I found none equal to `2^-164.8`. The only proved statement I read is Almeida et al.'s bound via the worst-case-`c_v` experiment, without a published number. As an indication only [R]: the same script with `c_v` removed and threshold 729 gives `2^-159.3`; this still models `c_u` as rounding of a uniform value, so it is not a proved figure either.
- The proof's section 4 remark that "Stehlé's proved bound is for key-independent messages" has no citation and I could not identify the source; not verified.

### 2.2 Is `(q_G + 1) × N × δ` a valid inference? [R]

Setting: for a G-query `(m, h)` the coins are fresh and uniform, independent of m and of the adversary's knowledge (including all secrets). `u` and the slots `I = Hs(u, h)` depend on the coins, not on m.

Write `p_i(m) = Pr_coins[key i fails to decode its component of Enc(m)]` and `δ_i = max_m p_i(m)`; `E[δ_i] = δ` in the HHK sense.

- **Factor N is valid, under one idealisation.** `FAIL` for one query is contained in `∪_i {i ∈ I and key i fails at its position}`. If the four `e2_j` are i.i.d. and independent of `(r, e1)`, then the `e2` at whichever position i lands in is a fresh sample, so each event has probability at most `p_i(m) ≤ δ_i`. Summing over i and taking expectation over keys gives `N·δ` per query, by linearity; the shared A does not matter. Because the coins are drawn after m is fixed, the bound holds for every m and every history, so summing over the `q_G + 1` relevant queries is the HHK Theorem 3.1 argument. Knowledge of the secrets does not help beyond the choice of m, which the maximum already covers.
- **The idealisation is not free.** In the implementation the four `e2_j` come from `coins` at nonces 6–9, and the adversary knows `coins`. Without treating the SHAKE-256 expansion as random (the `ε_enc` term of Almeida Theorem 5), the four positions are four different derandomised schemes and the rigorous union bound is `4N·δ`.
- **Factor 4 is provable only with an extra term.** If `u` has not been queried to `Hs` before, I is uniform and independent of keys and coins, so the per-query probability is at most `4 · avg_i δ_i`, expectation `4δ`. If `u` was already queried, the adversary knows the slots and that case must be bounded separately. This gives, per query,
  `4δ + min{ (q_Hs + q_G + 1)·2^-γ_u , N·δ }`, where `2^-γ_u` bounds the probability of the most likely `u`.
  With the proof's only bound, γ ≥ 71 (I re-checked the arithmetic: `(15/16)^768 = 2^-71.5`), the collision term exceeds `N·δ` as soon as `q_Hs + q_G > 2^-77`, i.e. always. So with what is proved, **N is what the argument delivers and 4 does not suffice**. 4 would suffice given a proved `γ_u` of roughly `165 + log2(q_Hs + q_G)` bits or more. The true min-entropy of u is plausibly far above that, but nobody has proved it here.
- No adversarial steering of slots toward a weak key is possible without that collision: the adversary can learn which u map to a weak key but cannot make fresh coins produce such a u.

### 2.3 First unsupported inference

Quoted from the proof, section 3 and section 4:

> `Pr[FAIL] <= (q_G + 1) x N x delta, delta = one-key failure probability maximised over messages`

> `(q_G + 1) N delta | with delta = 2^-164.86: q_G x 2^-147.9. At q_G = 2^64: 2^-83.9.`

The first line is valid for a δ defined as stated (with the i.i.d.-noise caveat). The unsupported step is the substitution of `2^-164.86` for that δ. That number is (a) by FIPS 203's definition a probability for a uniformly random m, (b) computed under the uniform-rounding heuristic that Almeida et al. say has no formal proof, and (c) stated for ML-KEM's single-key encryption, not for this scheme's key generation and noise derivation. The proof's own section 5 lists "a proved delta for adversarially chosen, key-dependent messages" as not covered, yet section 4 prints numeric bounds built on it.

What would support it: a proved bound on `E_keys[max_m Pr_coins[failure]]` for Kyber768 with uncompressed t, for example by evaluating Almeida et al.'s `CorrectnessBound` experiment rigorously (worst-case `c_v`, exact `c_u`), plus PRF terms for the derived noise.

---

## 3. Corrected statement

Classical ROM, independent-seed version, game of section 1:

`Adv_IND-CCA(A) ≤ 2·Adv_P4(B) + 2·q_G/2^256 + q_D/2^γ + (q_G + 1)·N·δ_HHK + ε_PRF`

- `Adv_P4`: symbolic. IND-CPA advantage (Katsumata et al. Def. 3.4, N = 4) against the encryption of `enc_det` with uniform coins. Not a published bound; see 1.4.
- `δ_HHK`: symbolic. `E_keys[max_m Pr_coins[Dec(sk, Enc(pk, m)) ≠ m]]` for the single-key scheme (uncompressed t, `d_u = 10`, `d_v = 4`, true binomial noise). No proved numeric value. `2^-164.8` is the heuristic average-case estimate.
- `N` may be replaced by `4 + min{(q_Hs + q_G + 1)·2^-γ_u/δ_HHK, N}`, which improves on N only with a proved `γ_u` far above 71.
- `ε_PRF`: SHAKE-256 expansion of coins and seeds (not in the original bound).
- QROM: not covered.

## 4. Other errors in sections 0–3 (brief)

1. **Missing PRF terms.** Sections 0–3 treat `r, e1, e2_j` and `(s_i, e_i)` as true samples; the scheme derives them from 32-byte strings. Affects P4, the "identically distributed keys" claim in section 2, and FAIL.
2. **Section 3, G3 constant.** With `Adv = |Pr[win] − 1/2|`, B's guess gives `Pr[A0] ≤ 2·Adv_P4 + 2·q_G/2^256`, not `+ q_G/2^256`. Negligible, but the stated inequality is off by that factor.
3. **Header is stale.** "Nothing implemented" is false: `fourslot.c` implements the scheme, including the section 0 simplification (K read from `G(m, h)`).
4. **Section 0 does not specify noise derivation.** It leaves open how `e2_1..e2_4` are obtained; the implementation's choice (one coins string, nonces 6–9) is what rows 4 and 2.2 depend on and should be in the scheme description.
5. **Section 3, γ.** The bound `q_D/2^γ` is used with γ as spreadness of the whole ciphertext; the same quantity restricted to u is what the factor-4 question needs, and the proof does not separate the two.
6. Not checked: the proof's reading of Cini et al. Theorem 10 and Derler et al. Theorem 3 (outside the two items).
