**Devin's numerical results check out.** I independently reproduced all seven rows in [commit 699beb7](https://github.com/ngzhengyu9797/pqc-research-archive/commit/699beb7d58bf27bfa59e8a443b203fb35d456696), including the improved Gaussian tail calculation, using a separate checker with upward-rounded arithmetic.

I also completed the missing real-key decoder test and found two additional parameter configurations worth examining.

## 1. Two additional candidates

The most interesting observation is that we can save 128 bytes by reducing \(d_v\) instead of \(d_u\).

| Distribution | \(d_u,d_v\) | Reconstruction | Ciphertext | One-slot failure bound |
|---|---|---|---:|---:|
| CBD2 reference | 23, 4 | Exact | 3,488 B | < \(2^{-55.57}\) |
| **CBD2, new comparison** | **23, 3** | **Exact** | **3,360 B** | **< \(2^{-39.57}\)** |
| CBD2 | 22, 4 | Lower endpoint | 3,360 B | < \(2^{-40.12}\) |
| Ternary | 22, 4 | Lower endpoint | 3,360 B | < \(2^{-47.18}\) |
| **Ternary, new comparison** | **22, 3** | **Lower endpoint** | **3,232 B** | **< \(2^{-33.31}\)** |
| CBD4, repetition | 21, 3 | Nearest | 4,256 B | < \(2^{-43.62}\) |

These bounds remain conditional on the sampler argument and fresh honest-message assumptions.

**My preferred 3,360-byte candidate is now CBD2 with \(d_u=23,d_v=3\).**

It retains the reference distribution, exact \(u\) reconstruction and existing slot-hash probability bound. Its reliability bound is only 0.55 bits weaker than the CBD2 lower-endpoint candidate.

Devin's ternary result is better on reliability, but §4a gives ternary a weaker estimated lattice-security margin.

| Distribution | Classical core-SVP proxy | Quantum proxy |
|---|---:|---:|
| Ternary | 108.6 | 98.6 |
| CBD2 | 113.0 | 102.6 |

Both remain heuristic estimates.

## 2. Review findings requiring corrections

I found no numerical error that invalidates the seven reported bounds. I did find several issues in the accompanying argument.

### A. The repetition decoder is not established as maximum likelihood

[§4b, lines 1369–1373](https://github.com/ngzhengyu9797/pqc-research-archive/blob/699beb7/puncture/burn/ibe/IBE_BURN.md#L1369-L1373) claims maximum likelihood for Gaussian noise.

A counterexample is four identical received residues of 2,095,104. The specified decoder outputs 1, while each residue is closer to the encoding of 0.

The reliability inequality remains valid. Remove the maximum-likelihood claim.

### B. The shared-coins argument needs one additional step

For repetition, the 16 sign patterns can have different squared norms. The four-slot calculation is justified through

\[
\left(\frac1{16}\sum_\epsilon f_\epsilon\right)^k
\leq
\frac1{16}\sum_\epsilon f_\epsilon^k.
\]

This validates Devin's implemented \(a\rightarrow ka\) calculation. I independently reproduced the four-slot repetition Chernoff exponent of approximately −145.9173.

### C. The live-slot probability needs narrower wording

The containment argument establishes

\[
\Pr[\text{at least one live AND all live slots fail}]
\leq 4p_1.
\]

It does not automatically establish that same bound conditional on an adversarially determined survival event.

The averaging must also include the uniform `Hid` targets alongside extraction and sender randomness.

### D. Lower-endpoint reconstruction is compatible with the reduction

I checked this against §§3.0–3.2.

- G1 requires deterministic slot decoding and tag matching.
- G2 depends on transmitted compressed symbols.
- G3 guesses the resulting match bits.
- The ring-LWE hybrid constructs the transmitted body.

Changing the receiver's reconstruction rule alone introduces no additional reduction term under that interface.

However, [line 1488](https://github.com/ngzhengyu9797/pqc-research-archive/blob/699beb7/puncture/burn/ibe/IBE_BURN.md#L1487-L1489) mentions a re-encryption check. IB-BP deliberately has no such check.

### E. Two minor numerical corrections

- \(2^{-47.2}\) is an approximation. The conservative strict claim is \(<2^{-47.18}\).
- Singleton bins comprise approximately 0.1953% of compressed symbols and 0.09774% of input residues. The document conflates the two percentages.

## 3. Real-key implementation test completed

I independently ran the pinned E-1/C-1 extractor with Falcon commit `5145a81`.

| Check | Result |
|---|---:|
| Certified master keys | 2 |
| C0–C3 | Both passed |
| Four-slot ciphertext bodies | 112 |
| Slot decodes | 768 |
| Decoded bits | 196,608 |
| Algebra mismatches | **0** |
| Bit errors | **0** |

The test covers integer packing, compression boundaries, shared coins, four distinct identities, both reconstruction rules and the additional parameter comparisons.

This is a decoder regression. It does not implement the complete authenticated KEM or measure extremely rare failure probabilities.

## 4. Files for Devin

I bundled the original three files unchanged, together with the new independent checkers, outputs, review and recommended instruction.

- **[Download complete review ZIP](sandbox:/workspace/shared/downloads/IB-BP-699beb7-review.zip)**
- [Single text file for copying into Devin](sandbox:/workspace/shared/downloads/IB-BP-review-paste.txt)
- [Detailed review](sandbox:/workspace/review_699beb7.md)

Devin cannot directly access this session's sandbox links. Upload the downloaded ZIP into Devin, or use the combined text file.

I checked the committed `fail_mills.json` through GitHub. The private Devin attachment itself was inaccessible.

## 5. Recommended next instruction for Devin

> Continue from commit 699beb7. Keep row A as the reference.
>
> Independently assess two additional rep=1 configurations:
>
> - CBD2, du=23, dv=3, exact u, 3,360 bytes. Expected one-slot Mills bound below \(2^{-39.57}\).
> - Ternary, du=22, dv=3, lower endpoint, 3,232 bytes. Expected bound below \(2^{-33.31}\).
>
> Integrate an integer decoder regression on certified E-1/C-1 keys for these and the existing rows. Check the attached independent implementation against your own derivation.
>
> Correct the live-slot probability statement, repetition maximum-likelihood claim, shared-coins Jensen step, singleton-bin percentages and mistaken re-encryption reference.
>
> Confirm security compatibility under §§3.0–3.2. Then pin the revised commit and send §§4b–4c and the test scripts to a fresh independent reader.
>
> Preserve the C3 review status and leave both hardness assumptions symbolic. Do not adopt new parameters yet.

**Research direction:** I would finish this reliability revision and then move to independent review of the outer security theorem in §3.2. That is now a higher priority for your broader research goal than another round of ciphertext-size optimization.

The practical advantage over reusable ML-KEM remains the proposed post-processing forward secrecy. Establishing that advantage convincingly is the central research question.