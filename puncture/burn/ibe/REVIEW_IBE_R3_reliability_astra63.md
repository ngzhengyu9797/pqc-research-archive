**The preliminary \(2^{-51.19}\) bound survives my independent check.** I also obtained conditional bounds below \(2^{-30}\) for both remaining parameter rows and found a promising smaller variance-1 configuration.

I read [IBE_BURN.md at ca69407](https://github.com/ngzhengyu9797/pqc-research-archive/blob/ca69407/puncture/burn/ibe/IBE_BURN.md) through the GitHub plugin, along with the parameter scripts, extractor sources and parent burn-pool specification. This session lacks `read_thread`, so I used your summary for continuity without relying on the three linked conversations.

## 1. Reliability results

These are independently calculated upper bounds using the E-1/C-1 extractor width and the one-identity Rényi transfer.

| Distribution | \(d_u,d_v\) | Rep | Ciphertext | Failure bound per live slot |
|---|---|---:|---:|---:|
| CBD variance 1 | 23, 4 | 1 | 3,488 B | **< \(2^{-51.19}\)** |
| Ternary | 22, 4 | 1 | 3,360 B | **< \(2^{-31.29}\)** |
| CBD variance 2 | 21, 3 | 4 | 4,256 B | **< \(2^{-39.5}\)** |
| CBD variance 1, proposed rounding | 22, 4 | 1 | 3,360 B | **< \(2^{-35.9}\)** |

All four clear the project's \(2^{-30}\) reliability target.

**Important qualification:** the pinned specification leaves `Decode` abstract, and `scan.py` describes repetition only as a soft sum. My results require the explicit decoder conventions in the accompanying proof, including nearest rounding and, for repetition, minimizing summed circular distances over positions \(k+256t\).

## 2. Review of the original derivation

### Independence — passes

For an exactly reconstructed \(u\), the pre-rounding decoding error is

\[
Z=rs_1-e_1s_2+e_2.
\]

Under the forward distribution in §3.11, the coordinates of \(s_1,s_2\) are independent discrete Gaussians.

For one output coefficient, negacyclic convolution uses each input coordinate exactly once, with a possible sign change. Consequently, the 2,048 product terms use disjoint independent random variables.

That validates the single-coefficient moment calculation. Different output coefficients remain correlated, which the union bound accommodates.

### Honest slot selection — passes with a scope restriction

The selected identity depends on

\[
H_s(u,H(h)).
\]

Although \(u\) depends on encryption randomness, the independent slot-selection oracle does not inspect identity targets or extracted keys. The selected identity therefore retains its original joint target-and-extraction distribution.

This supports the fresh-slot calculation. It does not establish the same bound conditional on arbitrary previous decoding failures, adversarial survival histories or a particular realized secret pool.

### Numerical reproduction — passes

Using the Falcon-ratio width \(\sigma<4397.311\), threshold \(1,833,212\), and \(\lambda=1/22000\), I obtained

| Stage | \(\log_2\) failure upper bound |
|---|---:|
| Forward distribution | −51.29984089 |
| After §3.11 transfer | −51.19984118 |

The claimed \(2^{-51.19}\) bound is conservative.

## 3. Compressed \(u\) and repetition

For compressed \(u\), the effective error is

\[
w=D(C(rh+e_1))-rh.
\]

The useful observation is that **conditioning on \(r\) restores coordinate independence over \(e_1\)**. I enumerated the possible conditional rounding distributions across every residue modulo \(q\), bounded their exponential moments, then averaged over \(r\).

This avoids assuming independent uniform compression noise.

For the ternary row, ordinary Chernoff alone was insufficient. A discrete-to-continuous Gaussian comparison with a Mills tail bound supplied the additional margin.

For repetition, I accounted for the shared encryption coins through the joint quadratic form of the four shifted convolution rows. The checker verifies all 16 sign patterns and both negacyclic wrap cases.

The resulting \(2^{-39.5}\) bound does not assume independent repetitions.

Likewise, the four selected slots share encryption randomness. **Do not raise a marginal failure bound to the fourth power.** Failure of all live slots is already contained in failure of the first live slot.

## 4. A promising parameter improvement

I recommend investigating **variance-1 CBD with 22-bit \(u\)** and a modified receiver reconstruction rule.

Keep the existing nearest-integer compression. Reconstruct each compressed symbol at the lowest integer in its compression bin:

\[
D_{\mathrm{low}}(j)=
\left\lceil\frac{(2j-1)q}{2^{d_u+1}}\right\rceil\bmod q.
\]

The worst conditional second moment drops from \(5/2\) under conventional nearest reconstruction to \(27/16\). The full exponential-moment calculation gives the \(2^{-35.9}\) bound.

This configuration offers:

- **128 bytes saved** against the 3,488-byte row.
- The same ciphertext length as the ternary row.
- The variance-1 ring-LWE distribution retained.
- No additional transmitted randomness or receiver state.

The §3.2 slot-hash collision term needs updating to \((10/16)^{1024}\), approximately \(2^{-694}\).

This is a candidate improvement requiring independent review. I have not established its novelty.

## 5. Reproducible work

I prepared and ran a standalone checker using Python's standard library, including conservative numerical rounding and explicit verification of the claimed exponents.

- [Full mathematical review](sandbox:/workspace/reliability.md)
- [Reproducible Python checker](sandbox:/workspace/reliability.py)
- [Verified numerical output](sandbox:/workspace/reliability.txt)

## 6. Recommended next instruction for Devin

No Devin result was attached to this message. I would give Devin the following independent review assignment.

> Review honest decoding reliability against commit ca69407. Independently derive the conditional bounds in reliability.md before consulting reliability.py.
>
> Check the one-coefficient independence argument, honest Hs selection, exact integer decoder thresholds, Gaussian cube comparison, compressed-u conditional moment enumeration, and repetition quadratic forms with shared coins.
>
> Independently assess the proposed 22-bit CBD2 lower-endpoint reconstruction, including the G2 min-entropy update and compatibility with the security reduction. Implement explicit integer encoding, compression, decompression and decoding tests.
>
> Identify any counterexample or missing hypothesis. Preserve the existing C3 conclusions and leave decision-NTRU and five-sample ring-LWE symbolic. Do not change the recommended parameters until the reliability argument has passed review.

**My recommendation:** retain the 3,488-byte row as the reference configuration while reviewing the 3,360-byte CBD2 candidate.

Reliability now looks substantially more promising. The broader research question remains whether the forward-secrecy benefit justifies the storage, availability and hardness trade-offs against reusable plain ML-KEM. Human review and the two symbolic hardness assumptions remain open.