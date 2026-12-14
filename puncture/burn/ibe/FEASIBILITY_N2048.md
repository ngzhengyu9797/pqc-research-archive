# IB-BP at N = 2048: feasibility study F1

2026-12-13. Requested by Ng / Astra 6.3 after `HARDNESS_REVIEW_H1.md` ("Proceed with an N=2048 feasibility study.
Do not adopt new parameters yet."). Written by Devin (AI). No human reviewer and no second AI reader has seen it.

**Status of everything below: exploratory.** N = 1024, q = 8,380,417, row A stays the reference design. No N = 2048
row is adopted, no certificate (C0–C3, sampler box, E-1/C-1 transfer) existed at N = 2048 when this was written
(a later finite pilot on 24 keys is in `PILOT_N2048.md`; statements below are as of F1), and both hardness
assumptions stay symbolic. Estimator figures are heuristic operation counts, not advantages. Nothing here is a
security, CCA, constant-time or deployment claim.

## 0. Pins and how to reproduce

| Item | Value |
|---|---|
| Repository state the study starts from | `74adc28` (H1); tags `ibe-burn-review-r1..r5` unmoved |
| Estimator | malb/lattice-estimator `67e4e7d7f658b572128c22698a0fb6226e1e8358`, Sage image `sagemath/sagemath@sha256:310dfe23…5edb565` |
| Sampler code base | tprest/falcon.py `5145a81`, unmodified on disk; `extract/extract_bench.py` unmodified |
| Machine | Intel Xeon Platinum 8259CL 2.5 GHz, Python 3.10.12, one core per process |

| Section | Script | Raw output |
|---|---|---|
| 1 | `hardness/primes_2048.py` | `hardness/primes_2048.txt` |
| 2 | `fail/fail_2048.py` | `fail/fail_2048.json` |
| 3 | `hardness/run_est.sh est2048` (`est2048.sage`); `ntru_proxy.sage`; `usvp_2016.py` | `hardness/est2048_67e4e7d.txt`, `est2048_raw/`, `ntru_proxy_67e4e7d.txt`, `usvp_2016.txt` |
| 4–6 | `extract/feas_2048.py`, `extract/gs_accept_2048.py` | `extract/feas_2048_q*.json`, `feas_2048_q16760833_first_run.log`, `gs_accept_*.json` |

## 1. The two moduli (established, exact)

Trial division and exhaustive root enumeration:

| q | prime | q − 1 | bits | distinct roots of x^2048 + 1 mod q |
|---|---|---|---|---|
| 16,760,833 | yes | 2^14 · 3 · 11 · 31 = 4092 · 4096 | 24 | 2,048 |
| 8,380,417 | yes | 2^13 · 3 · 11 · 31 = 2046 · 4096 | 23 | 2,048 |

Both split x^2048 + 1 completely, as Astra states. Unit-conversion term 1 − (1 − 1/q)^2048: 2^-13.0 and 2^-12.0.

## 2. Forward-law failure bounds (derived independently; forward law only)

Same method as §4b of `IBE_BURN.md`: exhaustive check of compression and of the decoder threshold over every
residue, then a Chernoff bound with the CBD2 moment generating function, and separately the bound conditional on
(r, e1) with the exact law of V = ‖r‖² + ‖e1‖² (4,096 CBD2 coordinates).

- **rep = 1.** A wrong bit implies |X| > T, X one coefficient of r·s1 − e1·s2; union over 256 bits and 2 signs.
- **rep = 2, copies at j and j + N/2.** The decoder sums the two circular distances. A wrong bit implies
  |X_0| + |X_1| ≥ T, hence |X_0 + X_1| ≥ T or |X_0 − X_1| ≥ T. X_0 ± X_1 = ⟨s, w_0 ± w_1⟩ with w_1 = ±J w_0,
  J = multiplication by x^(N/2). J is orthogonal and J² = −1, so ⟨w, Jw⟩ = 0 and ‖w_0 ± w_1‖² = 2V exactly
  (also checked in exact integers on 200 random vectors). Union over 256 bits, 2 combinations, 2 signs. The two
  copies share (r, e1); the identity is what makes that sharing harmless, so no independence is assumed.
- **Sampler width.** σ = η · 1.17 √q. Two choices are reported because the choice is open (section 5):
  η₁₀₂₄ = 1.298280 (the present constant) and η₂₀₄₈ = 1.311734 (Falcon's formula evaluated at N = 2048).

log2 of the bound that any of the 256 bits is wrong, one slot:

| # | q | du | dv | rep | Ciphertext | Public key | Astra (prelim.) | Mine, η₁₀₂₄: Chernoff / exact V | Mine, η₂₀₄₈: Chernoff / exact V |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 16,760,833 | 24 | 3 | 1 | 6,560 B | 6,144 B | < −35.71 | −35.722 / −35.738 | −34.815 / −34.830 |
| 2 | 16,760,833 | 24 | 4 | 1 | 6,688 B | 6,144 B | < −51.74 | −51.751 / −51.773 | −50.521 / −50.542 |
| 3 | 8,380,417 | 23 | 3 | 2 | 6,688 B | 5,888 B | < −34.70 | −34.722 / −34.738 | −33.815 / −33.830 |

Astra's three figures are confirmed (they correspond to η₁₀₂₄). With η₂₀₄₈ each bound is 0.9 to 1.2 bits weaker.

**What these are not.**
- They are bounds for s ← D_{Z^4096, σ}, the forward law. At N = 1024 the transfer to the real extractor costs
  about 0.1 bit, but it rests on C0–C3, the sampler box and §3.11, none of which exists at N = 2048. If the same
  certificates were obtained with the same per-call bound, the pool-wide Rényi exponent would double (twice the
  calls) and the cost would stay near 0.1 bit; that is a projection, not a result.
- Honest senders, fresh coins, one slot. Final sums in binary64, not interval-checked. The Gaussian-tail
  (Mills) sharpening of §4c, worth about 4 bits at N = 1024, was not redone.
- Row 3's decoder (sum of two circular distances against (q − 1)/2) exists only in the scripts.

## 3. Estimator comparison (heuristic; same tool, commit and conventions as H1)

Plain-LWE proxy for the five-sample ring-LWE term: n = 2048, secret and error from the same law, lowest log2
operation count over usvp, bdd, bdd-hybrid, dual and dual-hybrid. For variance 1 the dual-hybrid sample count was
swept over 1536, 1792, 2048, 2304, 2560 (best at 1,792 everywhere); ternary and variance 2 use the default call.

| Row | Core-SVP classical | Core-SVP quantum | MATZOV | Block size at the MATZOV minimum |
|---|---|---|---|---|
| N = 2048, q = 16,760,833, ternary | 250.31 | 228.62 | 272.21 | 852 |
| N = 2048, q = 16,760,833, variance 1 (configs 1, 2) | 259.00 | 236.38 | 280.06 | 883 |
| N = 2048, q = 16,760,833, variance 2 | 274.48 | 250.49 | 295.19 | 936 |
| N = 2048, q = 8,380,417, ternary | 261.96 | 239.44 | 283.15 | 893 |
| N = 2048, q = 8,380,417, variance 1 (config 3) | 270.76 | 247.33 | 291.71 | 923 |
| N = 2048, q = 8,380,417, variance 2 | 288.03 | 262.63 | 308.63 | 984 |
| ML-KEM-768 (sweep 512–768) | 173.45 | 159.70 | 195.24 | 586 |
| ML-KEM-1024 (H1 run, m = n only) | 241.76 | 221.42 | 261.95 | 823 |
| N = 1024 row A (H1) | 114.94 | 104.70 | 141.04 | 387 (at the MATZOV minimum) |

Reading, within this model only: every N = 2048 row is above the ML-KEM-768 figures by 68.92 to 114.58 bits
and above the ML-KEM-1024 figures by 7.20 to 46.68 bits, column by column over the six rows and three conventions
(corrected after Astra 6.3's check of the archived outputs; the first version said 69 to 113, which misstated the
upper end). Memory is free in all three cost models; the plain dual attack's
memory column is 2^196 to 2^225. This is one estimator at one commit and a rank-1 ring instance scored with an
unstructured model; the caveats of H1 Part B apply unchanged (no reduction for the bounded error law, the
dual-attack model is disputed, no second tool).

**Decision-NTRU side.** The estimator's NTRU model does not run at n = 2048 ("Incorrect bounds 2048 > 1784"; uSVP
returns no finite cost; the dense-sublattice routine exceeds the cache limit and was excluded). The same happens
when the key is written as plain LWE (`ntru_proxy.sage`), although that proxy reproduces block size 975 / 955
at N = 1024. So **there is no estimator output for NTRU key recovery at N = 2048.** As a substitute I evaluated
the standard 2016 condition by hand (`usvp_2016.py`): it returns 973 at N = 1024 (estimator: 975) and 1,962 at
N = 2048 for both moduli. That is a formula evaluation, not an estimate from the pinned tool, it covers key
recovery only, and the conditioning of the key law is not modelled. The dense-sublattice question at N = 2048 is
open. The support-count observation of H1 applies in the same way; I did not recompute it for N = 2048.

## 4. What ports and what does not (code reading plus a prototype run)

`extract/feas_2048.py` runs the unmodified `extract_bench.py` at N = 2048 by three substitutions and one added
table. It is the falcon.py baseline extractor, **not** E-1/C-1; `setup` and C0–C3 were not run.

| Component | Finding at N = 2048 | Status |
|---|---|---|
| FFT root table | falcon.py's table stops at 1,024. Roots for 2,048 built as ±√ of the 1,024 table (principal branch, binary64). Round trip exact to 10^-9; negacyclic product against exact integers: error 8.7 · 10^-10. | works; the C3 rounding analysis assumed the shipped table and must be redone for the computed roots |
| `ntru_solve`, `gs_norm` | Run unchanged (recursive, no size constant). fG − gF = q verified in exact integers on every key generated. One of seven runs hung in the solver's reduction loop (section 6). | works on 6 of 7 candidates; not robust |
| Norm test acceptance | 58 / 1,500 (q = 16,760,833) and 49 / 1,500 (q = 8,380,417), against 100 / 1,500 at N = 1024. | 3.3–3.9% against 6.7%: about twice the proposals |
| Key generation time | 289 to 639 s for six keys (1 to 79 proposals); the solver dominates. N = 1024: 122 s per candidate (104 candidates). | 2.4 to 5 times slower, Python |
| Identity hash | The 23-bit mask is wrong for a 24-bit q (half the targets would never occur). Mask set to the bit length of q; rejection sampling stays exactly uniform; acceptance 0.99902 for both moduli. | one-line change, needed for configs 1 and 2 only; changes Hid, so it is a specification change |
| Integer arithmetic | `rmul` chooses int64 or Python integers from the operand sizes, so it adapts. Basis FFT entries reach 2^17.5 to 2^17.8 (2^17.1 at N = 1024). | no obstacle seen |
| Tree build | 0.41 s (0.19 s at N = 1024); depth 12 instead of 11. | works |
| Extraction | Every output satisfies s1 + s2·h = Hid(i) mod q (164 extractions on 6 keys, both moduli); mean norm / (σ√(2N)) = 1.000 to 1.004. | works as a preimage sampler; says nothing about its law |
| Honest decryption | 0 bit errors in 164 slots × 3 settings; largest noise 0.50–0.80 of q/4. | algebra check only, no tail information |

## 5. What must be re-proved or recomputed before any N = 2048 row could be considered

None of this was done. Each item is a certificate or proof step that is specific to N = 1024 today.

1. **Width constant η (decision needed).** §3.11 uses only the one-dimensional bound ε(τ) at τ ≥ SIGMIN, not the
   smoothing parameter of the NTRU lattice, so both choices are admissible there:

   | | η₁₀₂₄ = 1.298280 kept | η₂₀₄₈ = 1.311734 |
   |---|---|---|
   | ε(τ) per call | 2^-47.0 | 2^-48.0 |
   | Pointwise ratio per extraction (4,096 calls) | 2^-34.0 (twice N = 1024) | 2^-35.0 (as N = 1024) |
   | Pool of 131,068 | 2^-17.0 | 2^-18.0 |
   | Largest exact leaf width, η · 1.17² | 1.77722 (inside the certified box, STOP = 1.7773) | 1.79563 (**outside** the box; inside Falcon's table limit 1.8205) |
   | Failure bounds of section 2 | as Astra's | 0.9–1.2 bits weaker |

   Measured on the six prototype keys (η₂₀₄₈): leaf widths 1.3118 to 1.7956, i.e. one key sits 4 · 10^-5
   above SIGMIN and at the top of the range. So with η₂₀₄₈ the sampler certificate of §3.7 (`cert_c1.py`) does not
   cover the widths and has to be recomputed on a larger box; with η₁₀₂₄ the per-call statement can be reused.
2. **Sampler budget.** Calls per pool double to 2^29.0, so the per-call target for ln R ≤ 2^-8 drops from 2^-36.0
   to 2^-37.0. With the existing per-call bound 4.757 · 10^-12 the pool total would be 2.554 · 10^-3 (was
   1.277 · 10^-3), still inside 2^-8; this is arithmetic on an N = 1024 certificate, valid only if item 1 keeps
   the box.
3. **C1 and the leaf lemma.** Same statements with T = 1.17² q; the exact-arithmetic check (`tree_cert.py`) must be
   rerun per key at N = 2048 (one more level, 2,048 leaves).
4. **C2 margins.** Binary64 width error and the two margins (width − SIGMIN, STOP − width) must be recomputed; the
   lower margin seen above (4 · 10^-5) is far smaller than the 3 · 10^-3 seen at N = 1024, though still large
   against a 2^-24 relative error.
5. **C3 centre error.** The constants c(n), ρ(n) gain one level, target norms grow by √2, and the FFT roots are no
   longer the shipped table. At N = 1024 the reduced-target bound was 2^-27.3 against the 2^-23 budget; I expect
   the margin to shrink by one to two bits but did not compute it.
6. **Setup refusal rate** and therefore the conditioned key law X | S(X): unmeasured at N = 2048.
7. **Reliability transfer, Mills sharpening, four-slot and shared-coin bounds, decoder regression:** to redo.
8. **Outer theorem:** the slot-hash and unit terms change numerically (N, q, du, dv enter); the structure does not.
   Row 3 additionally needs the rep-2 decoder specified in section 2 of `IBE_BURN.md`.

## 6. Costs measured (prototype, pure Python, baseline extractor, q = 16,760,833, η₂₀₄₈)

| | N = 1024 (§5a, Falcon ratio) | N = 2048 measured | Ratio |
|---|---|---|---|
| Public key | 2,944 B | 6,144 B (q 24-bit) / 5,888 B (q 23-bit) | 2.09 / 2.00 |
| Ciphertext | 3,488 B (row A) | 6,560 / 6,688 / 6,688 B | 1.88 / 1.92 / 1.92 |
| One identity key, Rice code, mean (max seen) | 1,824 B (1,842) | 3,781 B (3,795), k = 12 | 2.07 |
| Gaussian entropy of s2 | 1,811 B | 3,754 B | 2.07 |
| Extraction, mean | 62.9 ms | 126–140 ms | 2.0–2.2 |
| Key generation | 122 s per candidate | 289–639 s (six keys; a seventh hung) | 2.4–5 |
| Tree build | 0.19 s | 0.41 s | 2.2 |

ML-KEM-768 for scale: public key 1,184 B, ciphertext 1,088 B.

**Pool capacity against offline availability** (corrected after Astra 6.3's review; the first version called
slots / 4 the number of messages available, which is wrong). Each first message spends four hashed slots, and the
four slots of a new message can coincide with slots already spent, so slots / 4 is not a count of messages that
succeed. Model: each message spends four distinct slots, uniform and independent across messages, honest senders
only. After m messages the expected fraction of spent slots is 1 − (1 − 4/S)^m; the next message has every slot
spent with probability about that fraction to the fourth power (an approximation that treats its four slots as
independent; four independent draws per message would give 1 − (1 − 1/S)^(4m), equal to five digits here) (`extract/pilot_budget.py`).

| Slots S | Honest messages m | Slots spent | Next message: all four spent | Next message: at least one spent |
|---|---|---|---|---|
| 131,072 | 8,192 | 22.12% | 0.24% | 63.21% |
| 131,072 | 16,384 | 39.35% | 2.40% | 86.47% |
| 131,072 | 32,768 | 63.21% | 15.97% | 98.17% |

Whether a message with some but not all slots spent is still decryptable depends on the Dec rule of §2 (it tries
the surviving slots); I did not re-derive a delivery probability here. Storage and extraction time for a given
number of slots:

| Slots | Receiver state at N = 2048 | Extraction, one core, Python | N = 1024 state for the same slots |
|---|---|---|---|
| 131,072 | 472.6 MiB | 4.6–5.1 h | 228.0 MiB |
| 65,536 | 236.3 MiB | 2.3–2.6 h | 114.0 MiB |
| 32,768 | 118.2 MiB | 1.1–1.3 h | 57.0 MiB |
| 16,384 | 59.1 MiB | 0.6 h | 28.5 MiB |

So at equal storage N = 2048 halves the number of slots, and at an equal number of slots it doubles storage and
extraction time. Fewer slots also change the slot-collision terms of §3.2, which I did not re-evaluate.

**q = 8,380,417 at N = 2048 (config 3):** three keys (`feas_2048_q8380417_keys.jsonl`), 96
extractions, all preimages valid. Key generation 289, 537 and 537 s; extraction 126 ms; identity key 3,650 B mean
(3,669 max, k = 11; entropy 3,625 B), so 456.3 MiB for 131,072 slots; leaf widths 1.3137 to 1.7929; 0 bit errors
in 96 slots with the rep-2 decoder, largest noise 0.80 of the threshold scale q/4.

**One solver hang.** A fourth q = 8,380,417 run (seed 2026121304) did not produce a key in 49 minutes. A stack
sample taken twice, 10 minutes apart, showed it inside `ntrugen.reduce` at recursion depth 9 (degree 4), the
finite-precision Babai loop that falcon.py repeats until the quotient is zero. I killed it and did not diagnose
whether the loop cycles or is only slow. Six other keys completed in 5 to 11 minutes. falcon.py was written for
N ≤ 1024, so this is a compatibility risk for key generation at N = 2048 that needs a bounded or
higher-precision reduction; it also means the generator law at N = 2048 would have to say what happens on such
candidates.

## 7. Assessment

Established in this study: the two primes; the three forward-law bounds (confirming Astra's figures for η₁₀₂₄);
the rep-2 identity; the sizes; that the existing Python pipeline produces valid keys and preimages at N = 2048
after two small changes; the measured costs above.

Preliminary: every estimator figure; the η table; the projections in section 5.

Not established: anything about the sampler's law, C0–C3, the transfer, refusal rates, the NTRU side beyond a
hand formula, constant time, or any security level.

**Recommendation (for Ng's decision; nothing adopted).**
- N = 2048 is **practical to prototype**: no component fails, the costs are close to a factor 2 except key
  generation (up to 5, one-off, and the solver hung once in seven runs, which must be fixed first), and on the ring-LWE estimator axis it clears the ML-KEM-768 figures with a wide
  margin. I see no reason to switch priority to Module-NTRU on feasibility grounds.
- The margin is in fact much larger than the baseline needs (roughly ML-KEM-1024 level in this model) and is paid
  for with about 6.6 kB ciphertexts, 6 times ML-KEM-768. That is the argument for still examining Module-NTRU at
  total dimension about 1536 later: not because N = 2048 is impractical, but because it overshoots.
- Among the three configurations: config 2 (dv = 4) has by far the strongest forward bound for 128 B more than
  config 1. Config 3 costs the same bytes as config 2 with a bound 17 bits weaker; its advantages are the smaller
  public key (256 B), the unchanged Hid, and the higher estimator figures of the smaller modulus.
- If the study continues, the next step with the most information per effort is to run `setup` (C0–C3) on N = 2048
  keys with η₁₀₂₄, since that choice keeps the certified sampler box and decides items 1 to 6 of section 5 at once.

## 8. Limitations

- One AI author; no independent reader. Prototype in Python with binary64; not constant time.
- Six keys in total (three per modulus); small extraction samples (164); no tail measurement of any kind.
- The baseline extractor was measured, not E-1/C-1; E-1/C-1 at N = 1024 is slower than the baseline, and its
  N = 2048 cost is unmeasured.
- Estimator: one tool, one commit, unstructured models, memory free; NTRU model unavailable at this size.
- Full paper of Pellet-Mary–Stehlé still not read; subfield and Ideal-SVP literature not read (as in H1).
