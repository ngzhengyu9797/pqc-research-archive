# IB-BP at N = 2048: bounded generator and C0–C3 pilot (P1)

Status: exploratory experiment on top of `04bdfc7` (FEASIBILITY_N2048.md, "F1"). **Nothing is adopted.** N = 1024
row A stays the reference and no existing tag is moved. Everything below is my own work. The version pinned at tag
`ibe-n2048-pilot-p1` was read by one fresh AI reader (`REVIEW_N2048_P1_fresh_reader.md`); its corrections are applied
here after the tag and listed in §8, and the corrected text has had no reader. Astra 6.3's review of F1 supplied the instruction, the degree-4 formula and
four figures I compare against (marked). No human cryptographic review. Finite runs are not proofs; both hardness
assumptions stay symbolic.

Pilot parameters: N = 2048, width constant η = 1.298280334344292 (the N = 1024 Falcon ratio, unchanged),
q = 16,760,833. Configuration 2 (du 24, dv 4, rep 1, 6,688 B) is the primary row; configuration 1 (du 24, dv 3,
6,560 B) is run on the same keys. Configuration 3 (q = 8,380,417, du 23, dv 3, rep 2) is kept as a comparison.

Reproduce (falcon.py checkout in `FALCON_PY`, as in F1):

    Q2048=8380417 python3 extract/pilot_solver.py 2026121304 --diag 30000 --exact 4 --nolimit --f1   # section 1
    Q2048=16760833 python3 extract/pilot_deg8.py 2026121409 43 8 4000                                   # section 2
    Q2048=16760833 python3 extract/pilot_setup.py fresh 2026121401 32                                   # section 3
    Q2048=16760833 python3 extract/pilot_setup.py regress 101 48
    python3 extract/pilot_budget.py                                                                     # section 4
    python3 hardness/support_count_2048.py                                                              # section 6

## 1. The stalled seed and the exact degree-4 reduction

F1's stalled candidate is `default_rng(2026121304)` *after* the two self-test draws `feas_2048.py` makes
(`--f1`); without them the same seed gives a different, unremarkable key. On that stream the 101st proposal is the
first to pass the norm test, and falcon.py's binary64 reduction loop does this on it at degree 4:

| Passes | 0 | 10 | 100 | 1,000 | 3,000 | 10,000 | 30,000 |
|---|---|---|---|---|---|---|---|
| Max coefficient bits of (F, G) | 38,798 | 38,799 | 38,804 | 38,852 | 38,952 | 39,310 | 40,333 |

The 0, 1,000, 10,000 and 30,000 figures equal Astra's. (f, g) have 5,568 bits there. The binary64 denominator
ff* + gg* ranges from 3.9 to 2.2·10^30 over the four embeddings after the top-53-bit truncation, so one embedding
is lost to rounding; the loop diverges rather than cycles. I stopped it at 30,000 passes.

Exact step, as specified by Astra, in Z[x]/(x^4 + 1) (`n2048.py`: `projection`, `reduce_exact`):
A = F f* + G g*, D = f f* + g g* = d0 + d1 (x − x^3) (asserted), k = round(A·D(−x) / (d0² − 2 d1²))
coefficientwise with exact integers (ties upward), (F, G) ← (F, G) − k (f, g). The code asserts
D·D(−x) = d0² − 2d1² and that it is positive. Degree 2 uses the same step with D = d0.

Result on the stalled candidate: one exact step takes (F, G) from 38,800 to 5,568 bits (falcon.py's size measure,
which rounds up to a multiple of 8; the exact maxima are 38,798 and 5,565 bits); the exact residual
max |A D(−x)/det − k| is 0.4871 ≤ 1/2; the solver then completes and f G − g F = q holds in exact integers,
max |F|, |G| = 2,491, 2,310. Setup on that key passes C0–C3 with centre-error bound 2^−26.4179 (Astra: −26.418).
For seed 101 at q = 16,760,833 the pilot generator gives C3 = −25.632; Astra reports −24.970 for that seed, which I
could not reconcile without its files. (The pinned version said this key equals F1's bit for bit. That was
unsupported: F1 archived no key or hash, and its stream differs by the two self-test draws.)

## 2. Reduction limits, retries and the admitted key law

Generator `keygen_bounded` (`n2048.py`), one rng stream:

1. Draw f, g: 2N coefficients, each round(Normal(0, 1.17·sqrt(q/2N))), in falcon.py's order.
2. Refuse and redraw if (a) Gram–Schmidt norm² > 1.17² q; (b) f not invertible mod q; (c) g not invertible mod q;
   (d) the tower solver hits a gcd ≠ 1; (e) a reduction limit is hit.
3. Reduction at degree n of the tower: n = 2, 4: one exact step (no loop). n ≥ 8: falcon.py's binary64 loop,
   refused if it wants more than **4 + ⌊gap/16⌋** passes, gap = max(53, bits(F, G)) − max(53, bits(f, g)) at entry.
4. The candidate then goes to `extract_e1.setup`; a C0–C3 refusal also causes a redraw from the same stream.

On one fixed platform all tests are deterministic functions of (f, g), so the admitted law is: i.i.d.
rounded-Gaussian proposals conditioned on [(a)–(e) pass and C0–C3 pass], and h = g/f under that law. The predicate
is the concrete program, not a mathematical statement independent of it:
- the proposals come from NumPy's `Generator.normal` and `rint`; (a), the binary64 FFT loop behind (e), and C2, C3
  use binary64 arithmetic and `cmath.sqrt`. Another NumPy version, libm or CPU may admit a different set;
- `keygen_bounded` catches every `ValueError` from the solver and logs it as "gcd", so (d) means "any ValueError";
- other exceptions (`OverflowError`, `ZeroDivisionError`, an `AssertionError` inside the solver) are not caught:
  the program aborts instead of redrawing. None occurred in the pilot;
- `pilot_setup.py` treats an `AssertionError` in setup as a refusal and redraws; `extract_e1.keygen_certified` does
  not. The two programs therefore define the same law only on runs where no assertion fires (none did). The Decision-NTRU assumption for this
pilot is stated for that conditioned law, at this N, q and limit rule. It is a different law from H1's (new
dimension, new predicate (e)); nothing from H1 transfers, and no reduction to the unconditioned law is claimed.

The limit is a provisional empirical rule, not derived from an analysis. (The pinned version argued from 53 bits
per pass and 3.3 times headroom; that does not describe what the loop does.) What the archived pass counts show:
- degrees 8 to 512: the loop usually exits after 0 to 3 passes because its rounded quotient k is 0, while (F, G) is
  still thousands of bits larger than (f, g). It returns an unreduced pair silently, so pass counts at these degrees
  do not measure reduction, and the limit does not detect this;
- degree 1024 is where reduction happens: 462 to 485 passes for a gap near 11,550 bits, about 24 bits per pass, so
  4 + gap/16 leaves about 1.5 times headroom there;
- degree 2048: one pass. Observed slack is in §3.

One refusal by rule (e) occurred (seed 2026121409, proposal 43, degree 8, limit 366). Replaying it without a limit
(`pilot_deg8.py`): the binary64 loop exits by itself after 745 passes with (F, G) still at 8,745 bits against
2,944 for (f, g) (exact projection residual about 2^5812), that is, it returns an unreduced pair. An exact step at
degree 8 (D inverted through the norm tower, checked by D·adj = det) reduces the same input to 2,943 bits with
residual 0.355, and the key completes with f G − g F = q. falcon.py's own loop with no limit
(`pilot_solver.py 2026121409 --nolimit`) also completes this candidate, with the same max |F|, |G| = 3,414, 3,095;
the reader reports the two keys identical. So rule (e) refused a candidate that unmodified falcon.py accepts, and
the exact degree-8 step agrees with falcon.py on this one input. That is not evidence of a general exact solver at
degrees ≥ 8. (The pinned version said an exact solver would accept what the binary64 loop cannot; wrong.) Open
design points: the silent non-reduction at degrees 8 to 512, and a limit that refuses candidates falcon.py solves.

## 3. C0–C3, extraction and decryption

Regression keys (generated by the pilot generator while it was being developed, from seeds 101–103, 2026121301,
2026121304 and the F1 stream of 2026121304) and fresh keys (seeds chosen before running, first run reported, none
discarded) are kept apart. Only the F1-stream key is tied to F1; the others are not F1's keys. Refusal reasons are
archived for the fresh trials only; the regression files record proposal counts but not reasons.

**Refusals, fresh trials.**

| | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| Seeds | 2026121401–416 (16) | 2026121451–458 (8) |
| Proposals | 905 | 341 |
| Refused: norm | 885 | 329 |
| Refused: f or g not invertible | 0 | 0 |
| Refused: gcd | 3 | 4 |
| Refused: reduction limit | 1 | 0 |
| Solved | 16 | 8 |
| Refused by setup (C0–C3) | 0 | 0 |
| Admitted | 16 | 8 |

**Certificates.** C0 (f G − g F = q), C1 (norm), C2 (every leaf width in [η, 1.7773], binary64 against 2^−24),
C3 (reduced-target centre error ≤ 2^−23) all hold on every key.

| Set | Keys | C3 bound, worst to best (log2) | min width − η | 1.7773 − max width |
|---|---|---|---|---|
| Fresh, q = 16,760,833 | 16 | −24.79 to −26.59 | 0.00083 | 0.00122 |
| Fresh, q = 8,380,417 | 8 | −25.29 to −26.36 | 0.00142 | 0.00203 |
| Regression, q = 16,760,833 (101, 102, 103) | 3 | −24.91 to −26.03 | 0.00102 | 0.00148 |
| Regression, q = 8,380,417 (2026121301, 2026121304, F1 stream) | 3 | −25.45 to −26.42 | 0.00127 | 0.00183 |

Zero setup refusals bound the refusal rate (95%, 1 − 0.05^(1/n)) at 17.1% for the 16 keys at q = 16,760,833 and
31.2% for the 8 keys at q = 8,380,417; the two key laws differ, so they are not pooled. Neither is a certificate
rate. The two width margins are small (0.0008 and 0.0012 against a box 0.479 wide), but they mostly restate the
norm test (a), which already bounds the Gram–Schmidt norms the leaf widths come from, so they are not an
independent sign that C2 will refuse. (The pinned version predicted refusals from them; that did not follow.) C3,
with 1.8 bits of room on the worst key, is the condition more likely to bind; the sample is too small to say.

**Reduction passes, fresh trials** (all solver calls; slack = limit − passes used, smallest seen):

| Degree | 8 | 16 | 32 | 64–512 | 1024 | 2048 |
|---|---|---|---|---|---|---|
| Max passes, q = 16,760,833 | 366 (refused) / 314 | 3 | 3 | 1 | 485 | 1 |
| Smallest slack | 0 | 518 | 608 | 654 | 233 | 3 |

At q = 8,380,417: at most 2 passes at degree 8, 26 at 512, 462 at 1024 (smallest slack 228). (The pinned version
said 6 and 231, which were wrong.)

**Extraction (E-1/C-1 path, exact integer target and output), pure Python, one core.**

| | q = 16,760,833 | q = 8,380,417 |
|---|---|---|
| Identities per fresh key / total | 32 / 512 | 32 / 256 |
| Exact preimage relation holds | all | all |
| Extraction, mean | 151 ms | 160 ms |
| Identity key (Rice, k = 12 / 11), mean / max | 3,778 B / 3,794 B | 3,647 B / 3,670 B |
| 131,072 slots: storage | 472.2 MiB | 455.9 MiB |
| 131,072 slots: extraction | 5.5 core-hours | 5.8 core-hours |
| Generator, per admitted key | 139–173 s | 136–185 s |
| Setup with certificates | 18–25 s | 18–25 s |

Regression keys (48 identities each): 142–145 ms, same sizes. Timings are from a shared machine with several
jobs running, are not constant-time measurements, and vary by about 10% between runs.

**Finite decryption** (shared coins, compression as in §4c; not the authenticated KEM):

| Configuration | Keys | Bits | Bit errors | Worst noise / (q/4) |
|---|---|---|---|---|
| 2 (6,688 B), fresh | 16 | 131,072 | 0 | 0.490 |
| 1 (6,560 B), same keys and identities | 16 | 131,072 | 0 | 0.641 |
| 3 (6,688 B), fresh | 8 | 65,536 | 0 | 0.727 |
| 2 and 1, regression | 3 | 36,864 each | 0 | |
| 3, regression | 3 | 36,864 | 0 | |

These say nothing about the failure tail.

## 4. Sampler transfer with 4,096 calls (`pilot_budget.py`)

Conditional on: the per-call certificate of §3.7 (it concerns the base sampler on the box and does not involve
N), C0–C3 for the key, and §3.10(a), §3.11 read with N = 2048. I checked that those proofs use N only as a power
of two and through the call count; that reading has had no reviewer.

| Quantity | N = 1024 (report) | N = 2048 |
|---|---|---|
| Calls per extraction | 2,048 | 4,096 |
| Calls in the pool (131,068 extractions) | 268,427,264 | 536,854,528 |
| Per-call ln R_513 | 4.757092·10^−12 | same |
| Per-call target 2^−8 / calls | 1.4552·10^−11 | 7.2762·10^−12 (bound uses 65.4%) |
| Exact recursion vs forward law, per extraction | 1.4552·10^−11 | 2.9104·10^−11 |
| Pool: sampler term | 0.001276933 | 0.002553867 |
| Pool: exact vs forward | 1.9073·10^−6 | 3.8146·10^−6 |
| Pool total (ln R_513) | 0.001278841 | 0.002557681 = 2^−8.611 |
| Share of the 2^−8 allowance | 32.7% | 65.5% |

Astra's projected 0.002558 and 65.5% are confirmed. The same figures hold for both primes (the θ(0, σ) term is
below 10^−100000).

Transferred failure bounds, log2, (p·R)^(512/513) for one slot, from F1's forward Chernoff values:

| Configuration | Forward | One slot |
|---|---|---|
| 1 | −35.7229 | −35.653 |
| 2 | −51.7518 | −51.650 |
| 3 | −34.7229 | −34.655 |

**Corrected after the tag (Astra 6.3, 2026-12-14; see §9).** The pinned version had a fourth column "Four slots"
(−142.61, −206.60, −138.62) equal to four times the one-slot figure. That is the fourth power of a bound already
averaged over the sender's coins; the four slots share r and e1, so it is not a bound on the four-slot event. The
column is withdrawn. The shared-coins bounds are in §9 and `fail/fail_2048_k.py`.

**Underflow allowance.** With eleven merge levels the §3.10(b) recursion A_k ≤ √2 (1 + 2^−49) A_(k−1) + p,
p = 2^−1011, gives A_11 ≤ 106.84 p < 107 p (ten levels: 74.84 p < 75 p). 107·1.01·p < 2^−1004 < ETA = 2^−1000,
so `centre_cert.py`'s allowance covers N = 2048 without a code change; its header now says so. §3.10(b)'s text in
IBE_BURN.md still describes N = 1024 only and is left as it is.

## 5. Corrections to F1 (both of Astra's points confirmed)

- **Capacity:** slots / 4 is not a number of successful messages. With 131,072 slots and 32,768 independent honest
  messages, 63.21% of slots are spent in expectation and the next message finds all four spent with probability
  about 15.97%. Model: each message spends four distinct slots, uniform (as Hs is specified), so a given slot is
  spent with probability 1 − (1 − 4/S)^m; the fourth power treats the four slots as independent, an approximation.
  Four independent draws would give 1 − (1 − 1/S)^(4m); the two agree to five digits here. F1 §5 is rewritten with a table.
- **Estimator gap:** 68.92 to 114.58 bits above ML-KEM-768 (recomputed from F1's table, not a new Sage run); F1 said
  69 to 113.

## 6. Support count at N = 2048 (`hardness/support_count_2048.py`, exact rationals)

For both primes, |supp(h)| / |R_q^×| < 2^−15275 (maximum-entropy count of integer points in the C1 ball, divided
by the 4,096 signed rotations and by (q − 1)^2048); the next exponent is not established. This confirms Astra's
figure. As in H1, it only shows that the Decision-NTRU assumption cannot be statistical; it is not a
distinguisher and says nothing about computational hardness.

## 7. Not done, and limits

- No proof that the generator terminates or of its acceptance rate; 24 fresh keys.
- The limit rule is provisional (§2); exact reduction at degrees ≥ 8 is tested on one input only; the binary64
  loop's silent non-reduction at degrees 8 to 512 is not handled.
- η is the N = 1024 Falcon value; the same formula at N = 2048 gives about 1.3117. Whether every forward-law
  argument outside the §4 premises survives the smaller constant was not checked.
- §3.3–3.11 were not re-proved at N = 2048; the transfer in §4 is conditional on them.
- Only `extract_bench.py` is loaded by source substitution of N, Q and the hash mask (`n2048.py`); `tree_cert.py`,
  `centre_cert.py` and `extract_e1.py` are imported unchanged and read N and Q from it. Their comments still
  describe N = 1024.
- No interval arithmetic on the failure sums; no constant-time claim; pure Python throughout.
- NTRU-side estimator still does not run at N = 2048 (F1 §3).
- Astra's three sandbox files did not reach me, so its solver and checker were not compared with mine line by line.

## 8. Fresh-reader check of the pinned version (2026-12-14)

One fresh AI reader, on tag `ibe-n2048-pilot-p1`, derivations before reading this report; not a human review.
Report: `REVIEW_N2048_P1_fresh_reader.md`. I re-checked each point below against the archived outputs before editing.

Held: the degree-4 formula, determinant positivity, rounding and residual; the stalled-seed trace; every count in
the fresh refusal table; C0–C3 results; the §4 arithmetic (not its premises); 107p; the estimator gap; the support
count. Corrected after the tag, in the sections marked "pinned version": the q = 8,380,417 pass figures (§3); the
limit rationale and the description of the loop at degrees 8 to 512 (§2); the degree-8 candidate (§2); key
provenance (§1, §3); the reading of the width margins and the pooled refusal bound (§3); the admitted-law
statement (§2); the capacity model (§5); bit-size units (§1); source-substitution wording (§7). `centre_cert.py`'s
output labels `c(1024)`, `rho(1024)` are renamed `c(N)`, `rho(N)`. Not checked by the reader: §3.7, §3.10(a), §3.11
at N = 2048, and the consequences of keeping η.

## 9. Four-slot bound corrected for shared coins (2026-12-14, after the tag; no reader yet)

Error found by Astra 6.3, missed by me and by the fresh reader. Given (r, e1) the slot keys are independent, so
P(all k chosen slots fail) ≤ E_V[g(V)^k] with V = |r|² + |e1|² and g the one-slot bound given V; the pinned §4 used
(E_V g(V))^k. The N = 1024 section (IBE_BURN.md 4b(c)) already used the correct form; the error was confined to
`pilot_budget.py`. With the Chernoff g this is Astra's B_k = C^k e^(−kλT) M(ka)^4096, a = σ²λ²/2 (rep 2: σ²λ²),
M(t) = (6 + 8e^t + 2e^(4t))/16. My recomputation (`fail/fail_2048_k.py`, binary64, not interval arithmetic), log2,
four slots, after the transfer (B_4 R^4)^(512/513), R per extraction as in §4:

| Configuration | Pinned (withdrawn) | Chernoff, shared coins | Astra | Gaussian tail, linearised | Gaussian tail, exact law of V | Astra |
|---|---|---|---|---|---|---|
| 1 | −142.61 | −139.786 | −139.78 | −156.401 | −156.461 | −156.39 |
| 2 | −206.60 | −201.511 | −201.51 | −218.906 | −218.985 | −218.90 |
| 3 | −138.62 | −135.793 | −135.79 | −151.953 | −152.013 | −152.40 |

One slot, Gaussian tail, after transfer: −39.83, −56.02, −38.71 (Astra: configuration 2 below −56.02; confirmed).

The Gaussian-tail columns use the comparison lemma of IBE_BURN.md 4c(b) with n = 4096, T′ = T − |a|₁/2 and the
worst case |a|₁ ≤ 4N (rep 1) or 8N (rep 2, a = w₀ ± w₁). Configurations 1 and 2 agree with Astra. For configuration
3 my worst-case figure is 0.4 bit weaker than Astra's. Astra's −152.40 is what the linearised bound gives with
T′ = T − 2N (I get −152.408 that way), i.e. with |a|₁ ≤ 4N, which the worst case of w₀ ± w₁ does not satisfy. I
could not see Astra's derivation, so this is my inference. The figure is nevertheless implied (with 0.19 bit of room, in binary64 without interval arithmetic) by another
route: |a|₁ ≤ √(2N)·|a|₂ for every V (Cauchy–Schwarz), i.e. 64√V for rep 1 and 64√(2V) for rep 2 (the code also takes
the minimum with V, 4N and, for rep 2, 2|w|₁), and with that V-dependent shift the exact-law sum
gives −156.68, −219.24, −152.60 for configurations 1–3. All are conditional on the §4 transfer premises, concern
honest senders only, and are not security statements.

**Corrected in P3 (2026-12-14, `PILOT3_N2048.md` §1).** The paragraph above is wrong about configuration 3: the worst
case for a = w ± Jw is |a|₁ ≤ 4N, not 8N (pairwise, |x + y| + |x − y| = 2·max(|x|, |y|) ≤ 4 over N pairs), so T′ = T − 2N
is justified and Astra's −152.40 is a valid worst-case bound. Configuration 3's Gaussian columns in the table become
−152.408 (linearised) and −152.468 (exact law, interval upper endpoint); −151.953 and −152.013 were valid but weaker.

P1's decryption regression drew fresh sender coins per identity, so it never exercised a shared-coin body. P2
(`PILOT2_N2048.md`) replaces it with a four-slot shared-coin test.

