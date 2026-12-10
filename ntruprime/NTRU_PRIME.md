# NTRU Prime lap: can a non-cyclotomic KEM be fast at keygen, encaps and decaps?

Verdict: STOP. No construction change found that improves the trade-off while keeping the ring property.

## Earlier notes
LAB_NOTES entry 6: "prime-degree inert ring module KEM: TAKEN Dec 2026 by Cobalt (NTRU-LWR over F_p[x]/(x^p-x-1))".
That closed a design idea; it did not answer the speed question. Cobalt's own figures are unverified by me.

## Security target
ML-KEM-768 pre-quantum Core-SVP: 183 (my estimator run, earlier lap).
sntrup857 / ntrulpr857: 175 / 176 (designers' table). sntrup953 / ntrulpr953: 196 / 197.
857 is the closest set below, 953 the closest above; designers' Haswell table puts 953 about 7% slower than 857
at encaps. I measured 857 (slightly favours NTRU Prime). Estimates use different conventions; not re-derived.

## Measured, same pinned core (core 6, rdtsc medians, 20,001 runs, gcc 11.4, AVX2, quiet machine)
| | keygen | encaps | decaps | pk / ct bytes |
|---|---:|---:|---:|---|
| ML-KEM-768 (liboqs mlkem-native) | 32,972 | 34,298 | 44,018 | 1184 / 1088 |
| sntrup857 (libntruprime 20260717) | 1,257,366 (38x) | 91,738 (2.7x) | 102,066 (2.3x) | 1322 / 1184 |
| ntrulpr857 (SUPERCOP 20261018 factored kem.c + libntruprime subroutines, hand-built) | 88,206 (2.7x) | 107,590 (3.1x) | 135,388 (3.1x) | 1184 / 1312 |
| sntrup761 (Core-SVP 153, for reference) | 1,007,900 | 76,454 | 81,582 | 1158 / 1039 |

Caveats: ntrulpr857 figures are PROVISIONAL until known-answer tests pass. It was hand-assembled (SUPERCOP's own harness was too slow and was stopped); round trip and
implicit rejection checked, known-answer tests not run. libntruprime test suite not run. One machine.

## Components, p = 857 (same core)
mult in R/q 27,748 | mult in R/3 19,702 | inverse in R/3 153,020 | inverse in R/q 943,588 |
sort 857 x uint32 6,654 | system randombytes 3,428 B 24,768 | AES-256-CTR 3,428 B 2,634 |
SHA-512 of pk 6,200, of ct 5,658.
For scale: all of ML-KEM-768's ring arithmetic in encaps is about 2,800.

## Why each design is slow where it is
Streamlined (h = g/(3f)): keygen = 1/(3f) in R/q (75%) + 1/g in R/3 (12%) + 2 x 3,428 B system randomness (4%).
  Encaps is 1 mult; decaps is 2 mults in R/q + 1 in R/3 (r is recovered, so re-encryption is 1 mult).
LPRime (A = Round(aG)): no inversion. keygen 1 mult; encaps 2 (bG, bA); decaps 3 (aB, then re-encrypt bG, bA).
  The sender has no trapdoor, so a second multiple of b must be sent and recomputed.
Both: R/q is a field, so no NTT mod q; each mult goes through a larger auxiliary ring. The ring choice explains
this cost; it does not set a cycle floor (auxiliary-ring multipliers keep improving while the cryptographic ring is unchanged).

## Later work that already closes part of the gap (published, not measured here)
- Batch keygen with Montgomery's trick: sntrup761 819,332 -> 156,317 cycles per key at batch 32
  (OpenSSLNTRU, USENIX Security 2022). Amortized, sntrup761 only, authors' machine: no same-machine ratio to
  ML-KEM-768 follows from it. Batching saves nothing for LPRime, which has no inversion.
- Multiplier 1.99-2.16x faster on AVX2 for sntrup761 ("Pushing the Limit of Vectorized Polynomial Multiplications for NTRU Prime", ePrint 2023/604); whole scheme
  only 7-13% faster. ePrint 2023/1580: ntrulpr761 2.8-3.1x faster on Neon.
- f = 1 + 3F (classic NTRU) removes the R/3 inverse; designers rejected it for larger keys (spec 4.4).
- 20-25k of sntrup857 encaps and of both keygens is slow system randomness, an implementation choice.
Estimate with all of these applied to ntrulpr857 (mult ~14k, seed-expanded randomness):
keygen ~52k (1.6x), encaps ~80k (2.3x), decaps ~93k (2.1x). Estimate, not measured.

## Construction changes considered
1. Quotient key without inversion. In a field there are no nilpotents and no terminating series for 1/f; a large
   family of small f with cheap inverses would be exactly the structure the ring is chosen to avoid. (Reasoning, no proof.)
2. Shared-denominator ephemeral keys: keep f and 1/(3f), publish h_i = g_i/(3f) for fresh g_i (1 mult per key).
   Rejected: seizing f later decrypts every session made under it, so it gives no forward secrecy beyond plain
   key reuse; it also hands the attacker many samples with one secret. Still needs 1/g_i in R/3 (153k).
3. Fewer multiples in LPRime: needs a trapdoor (back to 1) or dropping re-encryption (no sound way known to me).
4. Shared transform of b, fixed public G with precomputed transform: implementation, covered by the spec's remarks.

## Reason to stop
The remaining gap is (number of multiplications) x (cost of a non-NTT multiplication). The first is fixed by the
quotient/product choice, both published; the second is an engineering quantity with no proven floor.
Even with both Streamlined inversions free, sntrup857 keygen leaves 1,257,366 - 943,588 - 153,020 = 160,758 cycles (4.9x ML-KEM-768). Every lever I found is batching,
a faster multiplier, or faster randomness, all published or engineering. Answer to the question: about 2-3x
ML-KEM-768 at all three operations today (measured), perhaps 1.6-2.3x with published techniques (estimate).
Geometry: no decoding bottleneck appeared; decoding is rounding/weight checks and is negligible.
