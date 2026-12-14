# IB-BP at N = 2048: exact-reduction generator and C0–C3 pilot (P2)

Status: exploratory experiment on top of `91aabc9`. **Nothing is adopted.** N = 1024 row A stays the reference;
Relative to `91aabc9` (P1's tag plus its post-review corrections), P1's files are unchanged except for the withdrawn
four-slot column (`PILOT_N2048.md` §9, `pilot_budget.py`). Everything below is my own work. The version pinned at tag
`ibe-n2048-pilot-p2` was read by one fresh AI reader (`REVIEW_N2048_P2_fresh_reader.md`); its corrections are applied
after the tag and listed in §6, and the corrected text has had no reader. Astra 6.3 supplied the instruction and the
figures I compare against (marked); its files did not reach me. No human cryptographic review. Finite runs are not
proofs; Decision-NTRU and five-sample ring-LWE stay symbolic; no constant-time or deployment claim.

Reproduce (falcon.py checkout in `FALCON_PY`; `KEYDIR2048` any empty directory):

    Q2048=16760833 python3 extract/p2_solver.py 101 --p1            # section 2: direct stream, P1 timing
    Q2048=16760833 python3 extract/p2_solver.py 101 --f1 --p1       # stream after the two self-test draws
    Q2048=16760833 python3 extract/p2_solver.py 2026121409 --p1     # P1's refused degree-8 candidate
    Q2048=16760833 python3 extract/p2_solver.py 2026121491 --p1     # proposal 123
    Q2048=8380417  python3 extract/p2_solver.py 2026121304 --f1     # F1's stalled candidate
    Q2048=16760833 python3 extract/p2_setup.py regress 2026121491 48
    Q2048=16760833 python3 extract/p2_setup.py fresh 2026121501 32 64   # section 3
    python3 fail/fail_2048_k.py                                     # section 4
    extract/p2_logs/run.sh is the second part of the batch (three regress runs and all fresh runs); the solver runs and
    the regress runs for 2026121409 and -2026121304 were launched by hand with the commands above. falcon.py at `5145a81`; outputs in extract/p2_*.json and extract/p2_logs/.

## 1. Generator and admitted law

`extract/n2048_p2.py` loads P1's module and sets `EXACT_DEGREES` to all eleven degrees 2, 4, …, 2048 and `_nmul` to
falcon.py's integer Karatsuba. At each degree of the tower the reduction is one exact step: A = F f* + G g*,
D = f f* + g g*, (adj, det) from `adjdet` with D·adj = det ∈ Z, det > 0 (asserted), k = ⌊(2·A·adj + det)/(2·det)⌋
coefficientwise (round half up), (F, G) ← (F, G) − k(f, g). No binary64 arithmetic and no pass limit remains in
the solver. Every step is re-checked from its output: the projection is recomputed and −det ≤ 2·num < det is
asserted for every coefficient.

**Uniqueness (my derivation, unreviewed).** Let f be invertible mod q and f G − g F = q. (i) The ideal (f, g)
contains q and (f, q) = R, so (f, g) = R; hence any two solutions differ by k(f, g) with k ∈ R (if (ΔF, ΔG) = t(f, g)
over the fraction field and a f + b g = 1, then t = a ΔF + b ΔG ∈ R). (ii) Replacing (F, G) by (F, G) − k′(f, g)
changes A/D by exactly −k′, and half-up rounding commutes with integer shifts. So the final step at degree 2048
returns the same (F, G) for every solution it is given: the unique one whose projection coefficients lie in
[−1/2, 1/2). The intermediate steps affect running time only. Whether the solver fails (falcon.py raises
`ValueError` when the two degree-1 norms are not coprime) also depends on (f, g) only. This agrees with Astra's
stated property; I did not see its proof.

**Corrected in P3 (`PILOT3_N2048.md` §2):** "conditioned on solvability" in earlier wording is inaccurate. The solver
requires gcd(N(f), N(g)) = 1 for the absolute norms, which is sufficient but not necessary for f G − g F = q to be
solvable; a constructed solvable input that the solver refuses is archived. The law is conditioned on the solver
returning. Also, `ValueError` in setup includes mpmath's `ComplexResult` (an arithmetic exception, P3 §3).

**Admitted law.** X ← falcon.py proposal (f, g rounded Gaussians from `numpy.random.default_rng`, binary64 FFT norm
test 1.17²q, then f invertible mod q, then g invertible mod q — corrected after the tag: the pinned text omitted g;
no proposal was refused for either reason), conditioned on: the solver not raising `ValueError`; and C0–C3 setup returning
(`p2_setup.py`: `ValueError`/`AssertionError` in setup = refusal, fresh X from the same stream). (F, G) is then a
function of (f, g). Compared with P1 the reduction-limit condition is gone, and no solver outcome depends on
floating point. Still platform-defined: the proposal sampler and norm test (NumPy, binary64), and the setup
certificates. As in P1, every `ValueError` in the generator is logged as "gcd" and any other exception aborts the
run instead of redrawing; none occurred. The Decision-NTRU assumption for P2 is for this law; it is not the P1 law
(P1 also refused on the pass limit) and neither is covered by a published reduction.

## 2. Regression candidates (not fresh trials)

| Candidate | q | Proposal | P2 = stored key | P1 on the same (f, g) | C3 log2 | Astra |
|---|---|---|---|---|---|---|
| seed 101, direct | 16,760,833 | 12 | P1 key: same F, G | same F, G | −25.632199 | −25.632199 |
| seed 101, after two self-test draws | 16,760,833 | 11 | — | same F, G | −24.970280 | −24.970280 |
| seed 2026121409 | 16,760,833 | 43 | no-limit falcon.py key: same F, G | refused, degree 8, > 366 passes | −24.972821 | — |
| seed 2026121491 | 16,760,833 | 123 | — | same F, G | −23.894486 | −23.8945 |
| seed 2026121304, after two draws | 8,380,417 | 101 | P1 key: same F, G | (P1 run not repeated) | −26.417903 | −26.418 |

All five: f G − g F = q exactly, C0–C3 pass, 48 extractions each with exact preimage relation, 0 bit errors in the
four-slot test of §3. Seed 2026121491 has 0.89 bit of C3 room and width margins 0.0008 / 0.0012; it is the
tightest key seen and is kept in the regression list.

Largest |projection residual| over these and the fresh runs is below 1/2 at every degree (largest 0.49998 at
degree 2048); the assertion never fired in 29 verified full solves (319 exact steps; the unverified timing reruns are not counted).
Gap bits by degree on seed 101: 23,232, 11,600, 5,800, 2,912, 1,464, 728, 368, 184, 91, 19, 0.

**Solver CPU time, same (f, g), same process, P2 without the re-check:**

| Candidate | P2 exact | P1 bounded | Machine state |
|---|---|---|---|
| seed 101 direct | 17.4 s | 136.8 s | one other short job |
| seed 101 direct | 22.4 s | 167.9 s | four solver jobs in parallel |
| seed 101 after two draws | 20.9 s | 154.8 s | four in parallel |
| seed 2026121491 | 18.8 s | 137.6 s | three in parallel |

P2 is 7.3 to 7.9 times faster in these four pairs, which are three distinct keys at one modulus on one machine; the
fresh reader measured 5.3 to 7.1 on four keys at both moduli, and Astra 9.79 s against 45.30 s. P1 makes 483–484
binary64 passes at degree 1024; I infer, without a per-degree timing, that this is where its time goes (pinned
version stated it as fact). Pure Python, no variance estimate; the machine-state column is from my notes, not from
an archived log.

## 3. Fresh trials (seeds fixed before running, none discarded)

Seeds 2026121501–2026121516 (q = 16,760,833) and 2026121551–2026121558 (q = 8,380,417); disjoint from all P1 and
regression seeds. 32 identities and 64 bodies per key and configuration.

| | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| Keys admitted | 16 | 8 |
| Proposals | 722 | 237 |
| Refused: norm / gcd | 700 / 6 | 227 / 2 |
| Refused by C0–C3 | 0 | 0 |
| Worst / best centre bound (log2) | −24.436 / −26.221 | −25.056 / −25.934 |
| Smallest width margin (either side) | 0.0002 (both moduli pooled) | |
| Extractions, exact preimage relation | 512 / 512 | 256 / 256 |
| Identity key, mean / max | 3,778 B / 3,792 B | 3,647 B / 3,668 B |
| 131,072 slots | 472.3 MiB | 455.8 MiB |
| Generator time per key (8 in parallel) | 89–125 s | 90–106 s |

Extraction took 159–269 ms (q = 16,760,833) and 223–268 ms (q = 8,380,417) per identity as per-key means with eight
processes in parallel (corrected after the tag; the pinned "250–260 ms" was the mean over keys), and 140–159 ms on the q = 16,760,833
regression keys with three; the extractor is P1's, so P1's 151 ms is the comparable figure.
Zero C0–C3 refusals in 16 and 8 keys bound the refusal rate only at 17.1% and 31.2% (95%), per key law.

**Four-slot shared-coin decryption (new in P2).** Per body: one m, one (r, e1), one u; four distinct slots chosen
by SHAKE-256 of u and H(h) among the key's extracted identities; fresh e2 per slot; each slot decrypted with its
own extracted key.

| Configuration | Bodies | Slot decryptions | Bits compared | Bit errors | Bodies with all four slots wrong | Largest noise / (q/4) |
|---|---|---|---|---|---|---|
| 1 (fresh keys) | 1,024 | 4,096 | 1,048,576 | 0 | 0 | 0.685 |
| 2 (fresh keys) | 1,024 | 4,096 | 1,048,576 | 0 | 0 | 0.559 |
| 3 (fresh keys) | 512 | 2,048 | 524,288 | 0 | 0 | 0.910 (per coefficient; the rep-2 decoder sums two) |
| 1 and 2 (regression keys) | 192 each | 768 each | 196,608 each | 0 | 0 | |
| 3 (regression key) | 48 | 192 | 49,152 | 0 | 0 | |

The slot hash here is a test function over 32 or 48 identities, not the scheme's Hs over 131,072 slots. A run of
this size says nothing about events of probability 2^−35 or smaller.

## 4. Reliability bounds with shared coins

See `PILOT_N2048.md` §9: corrected Chernoff −139.79, −201.51, −135.79 (equal to Astra's); Gaussian tail −156.40,
−218.91 (Astra −156.39, −218.90) and, for configuration 3, −151.95 with the worst-case |a|₁ against Astra's −152.40,
which I reproduce only with T′ = T − 2N; a V-dependent |a|₁ bound gives −152.60, so Astra's figure is a valid bound.
**Corrected in P3 (`PILOT3_N2048.md` §1):** the worst case for configuration 3 is |a|₁ ≤ 4N, not 8N, so T′ = T − 2N is
justified; the worst-case figure is −152.408 (linearised), −152.468 (exact law, interval), and my statement that
T − 2N "is not justified" (also in §6 below, where the reader agreed with it) was wrong.
The sampler budget (65.5% of 2^−8) is unchanged from P1 §4 and conditional on §3.7, §3.10(a), §3.11 at N = 2048;
Astra reports finding no N-dependent obstacle to keeping η, which I have not re-derived.

## 5. Not done, limits

- No reader yet; pinned for one at tag `ibe-n2048-pilot-p2`.
- The residual assertion (29 solves) tests the integer arithmetic only; it cannot fail in exact arithmetic. The
  empirical evidence for uniqueness is the equal-(F, G) comparisons: P1's solver on 3 keys (the reader adds a
  fourth), stored P1 or no-limit falcon.py keys on 3.
- The §3.7 per-call certificate is not regenerated at N = 2048.
- 24 fresh keys; C3 room as low as 0.89 bit on a regression key, so C3 refusals should be expected at scale.
- Interval arithmetic was not used for §4; timings are pure Python on a shared machine.
- Hardness: unchanged from H1/F1; estimator figures are heuristic operation counts.

## 6. Fresh-reader check of the pinned version (2026-12-14)

One fresh AI reader on tag `ibe-n2048-pilot-p2`, own derivations first; not a human review. Report:
`REVIEW_N2048_P2_fresh_reader.md` (its frozen notes: `REVIEW_N2048_P2_fresh_reader_part1_notes.md`). It disclosed that
it saw "P1 used a fourth power" in code comments before deriving the bound. I re-checked each point against the code
and the archived JSON before editing.

Held, by its own derivation or rerun: E_V[g⁴] and the invalidity of the fourth power; all Chernoff and exact-law
figures; worst-case shifts 4N and 8N; the V-dependent bound (−152.595); the uniqueness proof (plus its own test on
119 small-degree keys); `adjdet`, `projection`, the re-check; Karatsuba changes nothing; the five candidates with
proposal indices and C3; three fresh keys of its own, no setup refusal; the decryption test's structure; every
cell of the fresh tables. Corrected after the tag: g-invertibility in the admitted law (§1, error); extraction-time
range (§3, error); what the residual assertion shows (§5); timing wording and the degree-1024 inference (§2);
`run.sh` description and falcon.py revision; the baseline for "P1 unchanged"; `PILOT_N2048.md` §9's Cauchy–Schwarz
wording and "valid" (non-interval binary64, 0.19 bit of room). Left as recorded defects of the test script, no
result affected: `worst_noise_over_q4` is per coefficient for rep 2; sender coins are seeded by |seed|, so the two
seed-101 regression keys saw the same sender stream; `try_setup` treats `AssertionError` as a refusal where
`extract_e1.keygen_certified` catches `ValueError` only. Not checked by the reader: the transfer premises at
N = 2048, keeping η, any Astra figure, interval validity, hardness.

