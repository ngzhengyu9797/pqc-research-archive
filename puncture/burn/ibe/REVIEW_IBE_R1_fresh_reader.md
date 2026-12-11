# Independent review: IB-BP sampler pool bound, revision `ibe-burn-review-r1`

Reviewed: `ngzhengyu9797/pqc-research-archive` at tag `ibe-burn-review-r1` (commit `414691143992e5adce40bff054cd44b3127a3731`), document `puncture/burn/ibe/IBE_BURN.md` §3.2–§3.11, code and archives in `puncture/burn/ibe/extract/`, pinned `tprest/falcon.py` at `5145a81`. Brief: `REVIEW_BRIEF_IBE_R1.md` at main `9c94aa4`. Nothing in the repository was changed.

## 1. Verdict

**The claim holds after a stated narrowing.**

Claim as written: for every key the specified generator admits, the implemented joint law of the revealed pairs satisfies ln R_513(implemented ‖ forward) ≤ 1.278841 × 10⁻³ for the pool of 131,068 identities.

I found no error in the chain of reasoning and no place where the E-1/C-1 code computes something other than what §3.7–§3.11 analyse. The number 1.278841 × 10⁻³ does not change. The claim is not unconditional, and three narrowings are needed to state it correctly:

1. **Conditional on the arithmetic and tool assumptions**, all of which the text states (§3.7c–d, §3.9a, §3.10b, §3.11g). Two computer-assisted steps (the per-call certificate and the per-key tests C2, C3) are enclosures computed by unverified code. With them taken as premises, the rest is a proof.
2. **"Admits" must mean "`extract_e1.setup` returns on this key, on a platform satisfying the rounding model"**. C2 and C3 are predicates on the binary64 tree object and on mpmath output, so the admitted set is defined by a computation, not by a closed-form condition. No generator loop for the conditioned law K_3 exists in the code (finding B1); the bound is a per-key statement and does not need one.
3. **The pool total needs the full per-call endpoint 4.757092411243042 × 10⁻¹²**, not the "short literal bound" 4.758 × 10⁻¹² that §3.7(a) and §3.11(e) steps 1 and 3 quote (finding D1).

One step, the hand derivation behind C3 (§3.9b–c), I checked for structure but did not re-derive constant by constant. It is the least-checked link (finding A1). I have no evidence that it is wrong.

## 2. What the claim reduces to

For a fixed key passing C0–C3, with c uniform on [0, q)^N and fresh uniform bytes per call:

| Step | Statement | Where | My check |
|---|---|---|---|
| S1 | Each SamplerZ C-1 call with (μ′, σ′) in the box of §3.7(a) has ln R_513(P_C ‖ D_{Z,μ,σ}) ≤ 4.757092 × 10⁻¹² | `cert_c1.py` | Logic read in full; rerun; own exact-law test |
| S2 | Every σ′ the code passes is in [SIGMIN, STOP] and within 2⁻²⁴ relative of the exact width τ_i | C2, `tree_cert.py` | Read; rerun on six keys |
| S3 | Every μ′ the code passes is within 2⁻²³ of the exact centre μ_i on the same earlier integers, and \|μ′\| < 2⁵², for every c and every reachable history | C3, `centre_cert.py`, §3.9b–c | Structure read; rerun; empirical test |
| S4 | Rényi chain rule over the 2,048 calls with the supremum over histories | §3.11(e)1 | Verified |
| S5 | s is the same function of (c, z) in the code and in the exact recursion on the reduced target; the reduced and pinned exact recursions give the same law of (c, s) | §3.10(a), `extract_e1.py` | Verified |
| S6 | P_exact(c, s) / P_forward(c, s) = θ(0,σ)^{2N} / ∏ θ(μ_i, τ_i) ≤ exp(1.4552 × 10⁻¹¹) | §3.11(a)–(d) | Verified; own numerical test |
| S7 | R_a(P ‖ forward) ≤ R_a(P ‖ exact) · sup(exact/forward); projection to (c, s2); product over 131,068 independent extractions | §3.11(e)2–5 | Verified |

Total: 131,068 × (2,048 × 4.757092411243042 × 10⁻¹² + 1.455197294 × 10⁻¹¹) = 1.276933301 × 10⁻³ + 1.907298 × 10⁻⁶ = 1.2788406 × 10⁻³ ≤ 1.278841 × 10⁻³.

Remarks on individual steps, from reading:

- **S4.** The code's i-th centre is a deterministic function of (c, z_1..z_{i−1}); each call uses fresh bytes; the reference conditional is D_{Z, μ_i, τ_i} with μ_i on the same history. So R_a(P ‖ Q) ≤ ∏ sup_history R_a(P_i ‖ Q_i) applies. P_C has support of 38 integers per call inside the full support of the reference, so the divergence is finite and its direction is the one needed.
- **S5.** B = [[g, −f], [G, −F]], (−cF, cf)·B = (qc, 0) given fG − gF = q (C0). The code computes s = (u − qz)B/q in Python integers; `rmul` picks int64 convolution only when N·max|a|·max|b| < 2⁶², which excludes overflow. The call-order permutation `rc.ORDER` equals the permutation I derived independently from the recursion (second component first, even/odd split), so placing the integers by `ORDER` is the exact inverse FFT of the merged output.
- **S6(a).** The pointwise LDL identity and the split identity are correct; the child Gram [[X0, X1], [conj X1, X0]] is what the pinned `ffldl_fft` builds. At the bottom the two entries are equal and real, so each leaf pivot serves two calls with real centres.
- **S6(b).** Residuals are linear in (z − t) and unit-triangular in call order, so det(B)² = ∏ d_i; det B = ±q^N from C0. The lattice-index remark is not needed for this.
- **S6(c).** Normalisation checks: ∏ 1/(√(2π) τ_i) = q^N / (2πσ²)^N, which cancels the q^−N of uniform c. Both laws have support {(c, s) : s1 + s2·h = c}; this uses h = g/f, i.e. f invertible, which the proposal test enforces.
- **S6(d).** x = exp(−2π²τ²) at τ = SIGMIN/(1 + 2⁻²⁴) gives ε ≤ 7.1055 × 10⁻¹⁵; 2N·ε = 1.4552 × 10⁻¹¹. The direction τ_i ≥ σ′/(1 + 2⁻²⁴) ≥ SIGMIN/(1 + 2⁻²⁴) is correct.
- **S7.** If exact ≤ M·forward pointwise then Σ P^a/forward^{a−1} ≤ M^{a−1} Σ P^a/exact^{a−1}, so R_a multiplies by M. This is the pointwise composition §3.7(f) said was required; two order-513 divergences are not being added through an intermediate law.
- **S1.** I followed `cells()` line by line. With q_k = τ_k α_k e^{d_k}, P(k)/Q(k) = (1 + u_k)(1 + out′)/(1 + M) and Σ Q·ε = Q(outside support), so R^{a−1} ≤ 1 + (a−1)·out + Σ w·φ(ε); the code computes exactly this, with the Lagrange bound on φ. All four parameters (r_f, σ′, c, t) are covered by intervals whose union is asserted to be the box; this is an enclosure over the whole box, not a sample. Cells where a raw shift ≥ 64 cannot be excluded use α ∈ [0, 1 + a_hi], which covers the C-1 rejection. x′ ≥ 0 on the box holds because |m| ≥ z0 and 1/(2σ′²) > `INV_2SIGMA2` for σ′ ≤ 1.7773 < 1.8205; for z0 ≥ 1, x′ ≥ 0.0074, far above E_X, so the computed exponent is non-negative and `approxexp − 1` cannot be −1. The Horner constant (2 + 2⁻²⁹)/(1 − ρ_max) = 6.52 matches the recurrence. I did not re-derive every entry of the Lemma X/R table.
- **S3.** The decomposition is sound: errors are measured against the exact step applied to the erroneous input, and each newly created error is multiplied by a gain. The gain √(λ_max/d_l) and the residual bound both follow from the energy identity of §3.11(a) restricted to a subtree, which I verified. The eigenvalues of a child Gram are the two entries of the pivot vector, as stated. |z − μ′| ≤ 19 follows from the C-1 support floor(μ′) + [−18, 19]. The induction on call order makes the 2⁻²⁰ allowance in ρ_max non-circular. The CPython division `x / Q` of a complex by an integer is one rounding per component.

## 3. Findings

### (i) Gaps in the mathematics

**A1. C3's derivation is unreviewed in its constants (affects S3).**
First inference that is not independently supported: §3.11(e) step 1, "whose inputs lie in the box of 3.7(a) … for every history the code can reach (C2, C3)". For the centre this rests on §3.9(c): the bounds c(n) = ε_w(n) + (1 + √5)u, ρ(n), and the expression for ‖ω‖, and on `centre_cert.bound` implementing them. I confirmed the structure (above) and found no error, but I did not re-derive the per-operation constants or the second-order terms that the factor 1 + 2⁻⁴⁰ is meant to absorb.
Corrected statement: none needed if the derivation is right. Margin: the bound is 2⁻²⁷·⁰ to 2⁻²⁸·¹ against a tolerance of 2⁻²³, so a derivation error would have to be a factor above 16 to matter. Numbers: unchanged.

**A2. C1 is not used by the pool bound.**
Nothing in S1–S7 uses the norm test; C2 checks the widths directly. This is not an error. It means the pool bound holds for keys passing C0, C2, C3, and that C1 only shapes the key law for dNTRU. The text of §3.11(g) lists "C1 to C3" as what the bound rests on; C0 (for det B and the coset) should be listed and C1 need not be.

No other mathematical gap found in §3.7, §3.10(a), §3.11.

### (ii) Code does not implement what the text analyses

**B1. No code implements the specified generator.**
§3.8(e) and §3.9(f) define K_2, K_3 as "propose (f, g); require C1, f and g invertible, solver succeeds, C2 [, C3]; else resample". The only generator in the tree is `extract_bench.keygen`, which tests the binary64 `gs_norm` against 1.17²q; `extract_e1.setup` then refuses keys failing C0–C3. The composed law is the proposal conditioned on the binary64 test **and** C0–C3, a sub-law of K_3 (the binary64 test and C1 can disagree, as §3.8(e) itself says).
Effect on the claim: none, since the bound is a supremum over keys. Effect elsewhere: the dNTRU^x assumption is stated for K_3, which no code samples. Corrected statement: either define the specified generator as "`keygen` then `setup`, resample on refusal", or drop the binary64 test from the generator.

**B2. `samplerz_c.berexp_c` is described as a port of a branch-free form but uses a Python conditional for the mask.** No effect on the output law; constant time is not claimed.

I found no mismatch between `extract_e1.py`/`samplerz_c.py` and the law analysed: same tree object certified and used (bitwise check of normalised leaves), same operation order as the pinned `ffsampling_fft`, same SIGMIN, RCDT and `approxexp` as `cert_c1.py` reads from the pinned module.

### (iii) Stated assumptions, confirmed as needed

- **IEEE binary64 round-to-nearest, no fused contraction, CPython complex product.** Needed by S1 (Lemma X) and S3. Note the admitted key set is itself platform-dependent through this: a platform that contracts products builds a different tree, and the certificate is then about that tree. My machine is x86-64, CPython 3.10.12, GCC 11.4.
- **C `pow(y, 2.0)` within one ulp.** Needed by S1.
- **Correct mpmath interval arithmetic** (C2, C3, constants of S1) and **the author's interval class in `cert_c1.py`**. Needed; neither is verified.
- **Uniform, independent random bytes** for every call and **uniform independent Hid outputs** on distinct identities. Needed by S1, S4, S7; stated in §3.7(a) and game E0.
- **The checked tree is reused, not rebuilt.** Needed; enforced by `setup`.
- **Still symbolic and outside this claim:** dNTRU^x for the conditioned key law, five-sample RLWE, the rejection rate of C0–C3 on fresh proposals.

### (iv) Presentation defects

**D1. The short literal 4.758 × 10⁻¹² does not give the stated total.** 268,427,264 × 4.758 × 10⁻¹² = 1.277177 × 10⁻³, and with 1.9073 × 10⁻⁶ the total is 1.279085 × 10⁻³ > 1.278841 × 10⁻³. The table in §3.11(e) is right because it uses the archived endpoint 0.001276933300545133. Steps 1 and 3 of §3.11(e) should quote 4.757092411243042 × 10⁻¹² or the total should be stated as ≤ 1.279085 × 10⁻³ for the short literal. Either way the bound is far inside 2⁻⁸.

**D2. §3.10(c) still says "u in exact int64 arithmetic with a magnitude check"**; the code (revision 2/3) uses Python integers and never refuses. The following paragraph corrects this, but the sentence and the table (a revision 1 run) are stale.

**D3. §3.11(f) reports three path log ratios for "three identities"; the archived `exact_ratio_seed101.json` is the only record and fresh runs give different paths.** Expected (the integers are random), but the text should say the values are from one run.

**D4. §3.11(d): the per-extraction figure 1.4552 × 10⁻¹¹ coincides to four digits with the unrelated per-call target 2⁻⁸/268,427,264 = 1.4552 × 10⁻¹¹ of §3.7(e).** They are different quantities (1.455197 vs 1.455236 × 10⁻¹¹); a reader can easily conflate them.

**D5. §3.3–§3.6 and §3.9(d) remain in the document as history** with superseded statements; the brief flags this, the document's section headers do not all do so.

## 4. What was verified, and how

**By reading (reasoning checked):** §3.2 Rényi form; §3.7(a)–(e) and all of `cert_c1.py`; §3.8(d)–(f) and `tree_cert.py`; §3.9(a)–(g), §3.10(b) and `centre_cert.py` (structure, not constants); §3.10(a), (c) and all of `extract_e1.py`; `samplerz_c.py`; §3.11(a)–(g); pinned `ffsampling.py`, `fft.py`, `samplerz.py`, `falcon.normalize_tree`, `ntrugen.gs_norm`.

**By running (x86-64, CPython 3.10.12, numpy 2.2.6, mpmath 1.4.1):**

| Run | Result |
|---|---|
| Keys 101–106 regenerated by `ref_compare.getkey` | SHA-256 equal to `refcmp/key_sha256.txt`; tries 23, 2, 11, 14, 3, 13 |
| `tree_cert.py` on six keys | Identical to `tree_cert_keys.json` except timings; C0, C1, C2 all true |
| `centre_cert.py` on six keys | Identical to `centre_cert_keys.json` except timings; reduced C3 true (2⁻²⁷·⁰³ to 2⁻²⁸·¹⁵), pinned false |
| `cert_c1.py 128 128 16` | No enclosure failures; per call 4.757092411243042 × 10⁻¹², pool 0.001276933300545133, same cell as the archive |
| `exact_ratio.py 101 2` | Identity (a) to 2⁻²⁹⁰, (b) to 2⁻²⁸², triangularity true, path log ratios −5.4 × 10⁻¹⁵ and 2.1 × 10⁻¹⁴; bound block identical to the archive |
| Own script: energy identity, ∏ d_i = det(B)², call order, on random integer bases with n = 4, 8, 16, 64, real z and t, pinned tree code | Agreement to rounding (≤ 1.4 × 10⁻¹⁵ relative; Σ ln d − 2 ln\|det B\| ≤ 5 × 10⁻¹³) |
| Own script: `rc.ORDER` against my derivation of the call order | Equal |
| Own script: exact output law of `samplerz_c.samplerz` by enumeration (400 bits), 1,500 box points including σ′ = SIGMIN, STOP, μ′ = −2⁻⁵⁵, corners of (c, t) | Largest ln R_513 = 3.98532 × 10⁻¹², 0.838 of the certified bound; same value as the author's `cert_c1_check.json` |
| Own script: key 106, E-1/C-1 on 3 hashed identities and c = (q−1,…), 0, (⌊q/2⌋,…); binary64 (μ′, σ′) of all 12,288 calls against a 300-bit exact replay on the same integers | max \|μ′ − μ\| = 2⁻³⁹·⁰, max \|σ′/τ − 1\| = 2⁻⁴⁴·⁸, max \|z − μ′\| = 6.2; `setup` certified the key |

The reruns reproduce the archives; the verdict rests on the reading in §2.

**Not checked:**
- The per-operation constants of §3.9(c) and their implementation in `centre_cert.bound` beyond structure (A1).
- Every row of the Lemma X / Lemma R table in §3.7(d); the polynomial-error bound E_P was read, not recomputed.
- Correctness of mpmath's interval context, of numpy's binary64 operations, and of glibc `pow`.
- `extract_e1.py` end to end on keys 101–105 (only `setup` and extraction on 106, and `exact_ratio.py` on 101).
- Any key other than the six saved ones; the rejection rate of C0–C3.
- §3.3–§3.6 and §3.9(d) beyond confirming they are superseded; §3.2's games G1–G3 and E2–E3; the hardness terms; everything outside §3.2–§3.11.
