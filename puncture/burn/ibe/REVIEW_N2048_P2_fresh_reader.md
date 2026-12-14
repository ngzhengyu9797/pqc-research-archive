# Fresh-reader audit: IB-BP N = 2048 exact-reduction pilot P2

Target: `ngzhengyu9797/pqc-research-archive`, tag `ibe-n2048-pilot-p2` (commit `6e76d45`), directory `puncture/burn/ibe`.
`main` was not used. falcon.py at `5145a81`, numpy 2.2.6, mpmath, Python 3, 8-core VM.

**Status.** This is an AI reading, not a human cryptographic review. The pilot is exploratory and no N = 2048 parameter is
adopted; nothing below changes that. Finite runs are reported as finite runs. No PR, no push, no tag moved; the
repository working tree is identical to the tag (one accidental overwrite, restored, see Deviations).

Verdict scale: **holds** / **holds after a stated correction** / **does not follow** (with the first wrong or
unsupported step). Findings are classed as **error**, **gap** or **presentation defect**.

## 0. Summary of findings

| # | Class | Where | Finding |
|---|---|---|---|
| E1 | error | `PILOT2_N2048.md` §1 "Admitted law"; `IBE_BURN.md` 4g | The law is stated with "NTT invertibility of f" only. `n2048.keygen_bounded` also rejects when **g** is not invertible mod q. The admitted law is conditioned on that too (proposal mass about N/q: 1.2e-4 and 2.4e-4). No such rejection occurred in any archived or own run, so no number changes. |
| E2 | error | `PILOT2_N2048.md` §3, line 97 | "Extraction took 250–260 ms per identity with eight processes" does not match the archived JSON: per-key means are 159–269 ms (q = 16,760,833) and 223–268 ms (q = 8,380,417). |
| G1 | gap | `PILOT2_N2048.md` §5, line 127 | "The uniqueness argument and `adjdet` are checked by assertion on 29 solves": the residual assertion cannot fail in exact arithmetic for any input solution, so it tests the integer arithmetic, not uniqueness. The empirical evidence for uniqueness is the "same (F, G)" comparisons (P1 solver, stored keys), 4 + 3 cases. |
| G2 | gap | `PILOT2_N2048.md` §2 timing; `IBE_BURN.md` 4g | Four pairs are three distinct keys (seed 101 direct twice), one modulus, one machine. "7 to 8 times" holds for those four; I measured 7.1, 7.0, 5.3, 5.8 on four keys (two moduli). 4g's "17 to 22 s where P1's took 137 to 168 s" carries no such qualifier. "Almost all in the 483–484 passes at degree 1024" is inferred from pass counts; no per-degree time is archived. |
| G3 | gap | `PILOT_N2048.md` §9, `PILOT2` §4 | "Astra's figure is a valid bound" rests on a float64, non-interval sum with 0.19 bit of room (−152.595 vs −152.40). Stated as non-interval in §9; the word "valid" is conditional on that. |
| G4 | gap | `extract/p2_logs/run.sh` | Called "the batch as run", but it has no solver runs, no `regress 2026121409`, no `regress -2026121304`, whose outputs are archived. The falcon.py revision is not recorded. "Machine state" in the timing table has no archived evidence. |
| P1 | presentation | `PILOT2_N2048.md` line 4 | "P1 (… tag `ibe-n2048-pilot-p1`) is unchanged except for the withdrawn four-slot column" is true relative to `91aabc9`, not relative to the P1 tag (`91aabc9` already changed `PILOT_N2048.md`, `centre_cert.py` labels, `FEASIBILITY_N2048.md`). |
| P2 | presentation | `PILOT_N2048.md` §9 | The Cauchy–Schwarz formula is written only in its rep-2 form (64√(2V)) but figures are given for configurations 1–3. The code uses 64√V for rep 1 and additionally min(V, 4N) and 2|w|₁; the text does not say so. |
| P3 | presentation | `p2_setup.py` | `worst_noise_over_q4` for rep 2 is a single-coefficient figure, not the decoder's statistic (flagged in the PILOT2 table, not in the JSON key). Sender coins are seeded by `abs(seed)`, so seed 101 and −101 share one (r, e1, m, e2) stream. `slots()` does not terminate for fewer than 4 identities. |
| P4 | presentation | `p2_setup.py` vs `extract_e1.keygen_certified` | `try_setup` treats `AssertionError` as a refusal; the reference generator catches `ValueError` only. The two laws differ if an assertion ever fires. PILOT2 states the P2 behaviour correctly. |

No error was found in the corrected four-slot numbers, the uniqueness proof, the solver code, or the decryption test.

## 1. Part 1 (own derivations and runs)

Timestamps (machine clock, UTC): started 2026-12-14T03:59:52Z; notes for items 1, 2, 3, 5 written 04:07:42Z; Part 1 frozen
04:17:15Z with SHA-256 hashes, before any restricted file was opened. The frozen notes are attached as `PART1_NOTES.md`.

### Deviations (disclosed)
- Before deriving item 1 I read the docstring of `fail/fail_2048_k.py` and the comment in `extract/pilot_budget.py`
  (both are code under review). They state that P1 used a fourth power of an averaged bound. So the conclusion "the
  fourth power is invalid" was seen before I derived it; the derivation and all numbers are my own (`bounds.py`
  imports only `fail_2048.checks`).
- Solver and setup runs were launched concurrently; CPU times are `process_time` under load.
- Setup runs used 12 identities and 24 bodies (archived: 48 / 48 and 32 / 64), with `TAG=_review` so no archived file was overwritten.
- In Part 2, re-running `fail/fail_2048_k.py` overwrote the tracked `fail_2048_k.json`; I restored it with `git checkout`. Working tree is clean.
- `REVIEW_BRIEF_N2048_P2.md` was not opened except for a grep after Part 1.

### 1.1 Four slots with shared (r, e1) — derived
Slot j: v_j − s2_j·u = Encode(m) + X_j + e2_j + δ_v, X_j = r·s1_j − e1·s2_j (du lossless). Coefficient i of X_j is ⟨s_j, w_i⟩
with w_i a signed permutation of (r, e1), |w_i|² = V := |r|² + |e1|².
- rep 1: g(V) = min(1, 512·exp(−T²/(2σ²V))), T = B1 − 2 − Dv.
- rep 2: the two positions give a = w_i ± J·w_i (J = multiplication by x^(N/2)); ⟨w, Jw⟩ = 0, so |a|² = 2V and
  g(V) = min(1, 1024·exp(−T²/(4σ²V))), T = need2 − 2(2 + Dv).
- Given (r, e1) the four slot keys are independent, so **P(all four fail) ≤ E_V[g(V)⁴]**.
- **The fourth power of the one-slot bound is not valid**: (E g)⁴ ≤ E g⁴ by Jensen, strictly unless g(V) is constant. It is smaller than the bound that the argument supports.
- One-λ form: E g⁴ ≤ C⁴ e^(−4λT) M(2·rep·σ²λ²)^(2N), M(t) = (6 + 8e^t + 2e^(4t))/16.

Gaussian-tail comparison (IBE_BURN.md 4c(b), n = 2N = 4096, then Q(x) ≤ φ(x)/x), shift |a|₁/2:
- **rep 1**: |a|₁ = |r|₁ + |e1|₁ ≤ 4N, shift ≤ **2N = 4096**.
- **rep 2**: |a|₁ ≤ 2|w|₁ ≤ 8N, shift ≤ **4N = 8192**; attained (all entries ±2, r_i = ±r_(i+N/2)), so T − 2N is not a valid worst-case shift.
- V-dependent alternative, valid for every (r, e1) because the bound is increasing in the shift:
  rep 1 |a|₁ ≤ min(V, √(2N·V), 4N); rep 2 |a|₁ ≤ min(2|w|₁, √(2N·2V)).

Thresholds from `fail_2048.checks`: T = 3,142,653 / 3,666,429 / 3,142,652. Forward bounds, log2 (float64 law of V, mpmath for one-λ; not interval arithmetic):

| Config | k | Chernoff, one λ | Chernoff per V | Gaussian tail, worst-case shift | Gaussian tail, V-dependent shift | (one slot)⁴ — not a bound |
|---|---|---|---|---|---|---|
| 1 | 1 | −35.7229 | −35.7389 | −39.9200 | −39.9787 | |
| 1 | 4 | −140.0587 | −140.1176 | −156.7661 | −156.9895 | −142.89 / −159.68 |
| 2 | 1 | −51.7518 | −51.7733 | −56.1555 | −56.2232 | |
| 2 | 4 | −201.9041 | −201.9815 | −219.4130 | −219.6671 | −207.01 / −224.62 |
| 3 | 1 | −34.7229 | −34.7389 | −38.8024 | −38.9540 | |
| 3 | 4 | −136.0586 | −136.1175 | −152.3098 | −152.8927 | −138.89 / −155.21 |

Config 3 with the unjustified shift 2N: −152.7660 (k = 4). The Rényi transfer was not applied in Part 1 (it needs the §3.7 certificate, out of scope).

### 1.2 Exact Babai step — derived
**The output does not depend on the solution supplied.** Two solutions differ by (ΔF, ΔG) with f·ΔG = g·ΔF; c = ΔF/f in the
fraction field. The ideal (f, g) contains q and f is a unit mod q, so (f, g) = R; with a·f + b·g = 1, c = a·ΔF + b·ΔG ∈ R.
The projection shifts by the integral c, `_rdiv(a + c·d, d) = _rdiv(a, d) + c`, so the output is the same: the unique
solution with projection in [−1/2, 1/2)^N. Without invertibility of f the argument fails.

Code: `adjdet` (D(x)D(−x) even, recursion, sign of det fixed by content removal) and `projection` (asserts D·adj = det, det > 0) are correct.
`reduce_exact` implements the step. The re-check in `n2048_p2.py` recomputes the projection of the output and asserts
−det ≤ 2·num < det; in exact arithmetic this cannot fail, so it tests the arithmetic only, and it does not re-check
f·G − g·F = q (`p2_solver.py` does, at the top degree; `tree_cert` C0 does for keys reaching setup).
**Karatsuba changes no result**: both multipliers are exact Python-integer arithmetic.
Test (`uniq_test.py`): degrees 2–64, 119 keys, 6 integral shifts up to 10^15, both multipliers, independent `Fraction` solve: identical outputs; no exact −1/2 tie seen.

### 1.3 Law of admitted keys — derived from the code
Proposal: (f, g) = rint of 2N binary64 normals, sd 1.17·√(q/2N), NumPy `default_rng`. Accepted iff, in order:
(i) `gs_norm(f, g, q)` ≤ 1.17²·q, **evaluated in binary64 FFT**; (ii) f invertible mod q; (iii) **g invertible mod q**;
(iv) `ntru_solve` does not raise `ValueError` (gcd of the degree-1 norms ≠ 1). `ReduceLimit` is unreachable. (F, G) is the function of (f, g) of 1.2.
`p2_setup.py fresh`: additionally conditioned on C0–C3 setup returning, as evaluated by `tree_cert` / `centre_cert` on this platform.
Besides (f, g) it depends on: NumPy's normal stream, binary64 FFT / libm near the norm threshold, the certificate programs' numerics, the falcon.py revision. No pass limit, no solver history.
- **Redraw**: "norm", "f not invertible", "g not invertible", `ValueError` from the solver ("gcd"); in `try_setup`, `ValueError` and `AssertionError`.
- **Abort**: `AssertionError` inside `keygen_bounded` (projection asserts, residual re-check), any other exception, everything in `regress` mode.

### 1.4 Runs
`p2_solver.py --p1` (11 exact steps each; every residual in [−1/2, 1/2)):

| Seed, stream, q | Admitted proposal | Refusals | f G − g F = q | Max residual (any degree) | P2 CPU s | P1 CPU s | P1 result |
|---|---|---|---|---|---|---|---|
| 101 direct, 16,760,833 | 12 | 11 norm | exact | 0.499896 | 11.50 | 81.50 | same (F, G); 483 passes at 1024 |
| 101 `--f1`, 16,760,833 | 11 | 10 norm | exact | 0.499935 | 11.41 | 79.83 | same (F, G); 483 passes at 1024 |
| 2026121409, 16,760,833 | 43 | 42 norm | exact | 0.499849 | 12.27 | 1.46 | refused at degree 8 (366 passes, gap 5,792 bits) |
| 2026121491, 16,760,833 | 123 | 119 norm, 3 gcd | exact | 0.499965 | 13.54 | 72.40 | same (F, G); 484 passes at 1024 |
| 2026121304 `--f1`, 8,380,417 | 101 | 100 norm | exact | 0.499914 | 12.27 | 70.58 | same (F, G); 459 passes at 1024, 13 at 512 |

P1/P2 CPU ratio where P1 returns: 7.1, 7.0, 5.3, 5.8.

`p2_setup.py` (12 identities, 24 bodies):

| Mode, seed, q | Proposals | Refusals | C0–C3 | Centre bound log2 | Decryption test |
|---|---|---|---|---|---|
| regress 2026121491, 16,760,833 | 123 | — | all true | −23.89 | configs 1, 2: 0 bit errors |
| regress 101, 16,760,833 | 12 | — | all true | −25.63 | configs 1, 2: 0 |
| regress 2026121409, 16,760,833 | 43 | — | all true | −24.97 | configs 1, 2: 0 |
| regress −2026121304, 8,380,417 | 101 | — | all true | −26.42 | config 3: 0 |
| fresh 777000111, 16,760,833 | 100 | 99 norm; no setup refusal | all true | −24.68 | configs 1, 2: 0 |
| fresh 314159265, 16,760,833 | 29 | 27 norm, 1 gcd; no setup refusal | all true | −26.11 | configs 1, 2: 0 |
| fresh 777000222, 8,380,417 | 29 | 27 norm, 1 gcd; no setup refusal | all true | −25.59 | config 3: 0 |

Exact preimage relation true on all 84 extractions. 24 bodies / 96 slot decodes per configuration and key.

### 1.5 Decryption test — read, and exercised by the runs above
- One (r, e1, m) and one u per body, reused across the four slots; fresh e2 per slot: **yes**.
- Four distinct identities per body (`assert len(set(S)) == 4`), each encrypted to Hid(i) and decrypted with that identity's own extracted s2: **yes**.
- Compress / Decompress are the formulas `fail_2048.checks` analyses; du losslessness is asserted per body: **correct**.
- rep 2: positions b and b + N/2, decoder sums min(w, q − w) over the two and compares with (q − 1)/2: **correct**; rep 1 decoder correct.
- Defects: P3 above. The test says nothing about the tail (the code says so).

## 2. Part 2: audit

Method: every number in `PILOT2_N2048.md`, `PILOT_N2048.md` §9 and `IBE_BURN.md` 4g was recomputed from the archived
`p2_*.json`, `p2_logs/*` and `fail_2048_k.json` by script, and compared with Part 1. `fail_2048_k.py` was re-run: equal to the archive to 6e-14.

### 2.1 `PILOT_N2048.md` §9 and the withdrawn column
| Item | Verdict | Basis |
|---|---|---|
| Withdrawal of the "Four slots" column; reason given | **holds** | Part 1.1 (derived). |
| P(all k fail) ≤ E_V[g(V)^k]; B_k = C^k e^(−kλT) M(ka)^4096 with a = σ²λ²/2 (rep 2: σ²λ²) | **holds** | Same as my one-λ form (derived). |
| "4b(c) at N = 1024 already used the correct form" | holds (read only) | IBE_BURN.md 4b(c) and line 1624 read; N = 1024 code not run. |
| Chernoff column −139.786, −201.511, −135.793 | **holds** | My forward values + the stated transfer give −139.7857, −201.5106, −135.7934. |
| Gaussian tail, linearised −156.401, −218.906, −151.953 | **holds** | Archived JSON; I checked the linearisation step (V^(k/2) ≤ (k/(2eb))^(k/2) e^(bV), Mills ≤ exponential) in Part 2; not independently recomputed. |
| Gaussian tail, exact law −156.461, −218.985, −152.013 | **holds** | Mine: −156.4605, −218.9853, −152.0129. |
| One slot −39.83, −56.02, −38.71 | **holds** | Archived linearised k = 1. |
| Worst case |a|₁ ≤ 4N (rep 1), 8N (rep 2) | **holds** | Part 1.1; archived T′ = T − 4096 and T − 8192. |
| Config 3: T′ = T − 2N is not justified by the worst case; reproduces −152.408 | **holds** | Part 1.1 (8N is attained); archived −152.4082. That this is what Astra did is the author's inference and is labelled so. |
| |a|₁ ≤ √(2N)·|a|₂ = 64√(2V); V-dependent figures −156.68, −219.24, −152.60 | **holds after a stated correction** | The inequality is right (4096 coordinates, |a|₂² = 2V for rep 2) and the bound is monotone in the shift. Mine: −156.6834, −219.2389, −152.5947. Correction: say 64√V for rep 1 and that the code also takes min with V, 4N, 2|w|₁ (P2). |
| "Astra's figure is nevertheless a valid upper bound" | **holds after a stated correction** | −152.40 is weaker than −152.595, so it is implied by the V-dependent bound, not by the 2N derivation; margin 0.19 bit in non-interval float64 (G3). |
| "conditional on the §4 transfer premises, honest senders only, not security statements" | **holds** | Wording is within what is shown. Astra's own figures could not be checked (not archived). |
| "P1's decryption regression drew fresh sender coins per identity" | read only | Not re-checked against P1 code paths beyond `extract_bench.py`. |

### 2.2 `PILOT2_N2048.md`
| Item | Verdict | Basis |
|---|---|---|
| §1 generator description (all eleven degrees exact, Karatsuba, half-up, no binary64 and no pass limit in the solver, re-check) | **holds** | Code read; Part 1.2. |
| §1 Uniqueness argument | **holds** | Same proof as Part 1.2, derived independently. "Intermediate steps affect running time only" and "failure depends on (f, g) only": hold. |
| §1 Admitted law | **holds after a stated correction** | First wrong step: "NTT invertibility of f" — add invertibility of g (E1). The rest (redraw / abort, platform dependence, "not the P1 law", no published reduction) agrees with Part 1.3. |
| §2 regression table (proposal indices 12, 11, 43, 123, 101; same F, G; P1 refusal at degree 8; C3 values) | **holds** | Archived logs; proposal indices, exactness, refusal and C3 reproduced in my runs. "(P1 run not repeated)" for seed 2026121304: I ran it, P1 returns the same (F, G). Stored-key comparisons: read from the archive only (I do not have those key files). Astra column: not checkable. |
| "All five: exact, C0–C3 pass, 48 extractions, 0 bit errors"; 0.89 bit of C3 room; margins 0.0008 / 0.0012 | **holds** | Archived JSON. |
| "largest 0.49998 at degree 2048"; "29 verified full solves (319 exact steps)"; gap bits | **holds** | 0.499984 (seed 2026121511); 24 × 11 + 5 × 11. |
| Timing table | **holds** | Archived values 17.39/136.76, 22.37/167.90, 20.86/154.77, 18.83/137.64. Machine-state column unverifiable (G4). |
| "P2 is 7 to 8 times faster here … Four paired measurements, pure Python, no variance estimate" | **holds**, with G2 | Ratios 7.3–7.9; wording is limited to "here" and states the sample. Not a general speed claim; my ratios were 5.3–7.1. |
| "P1's time is almost all in the 483–484 passes at degree 1024" | **does not follow** from the archive | First unsupported step: no per-degree timing is recorded; only pass counts. Plausible, not shown (G2). |
| §3 fresh table (16 / 8 keys, 722 / 237 proposals, 700 / 6 and 227 / 2, 0 setup refusals, centre bounds, margin 0.0002, 512 / 512 and 256 / 256, key sizes, pool MiB, generator time) | **holds** | Every cell recomputed from the 24 JSON files. |
| "Extraction took 250–260 ms per identity with eight processes" | **does not follow** | E2. "140–159 ms on the regression keys" holds; "with three" is consistent with `run.sh` for three of the four keys. |
| "17.1% and 31.2% (95%)" | **holds** | 1 − 0.05^(1/16), 1 − 0.05^(1/8). |
| Four-slot decryption table | **holds** | Sums over archived JSON; structure confirmed in Part 1.5. |
| "says nothing about events of probability 2^−35 or smaller" | **holds** | |
| §4 summary of §9; "65.5% of 2^−8" | **holds**, subject to 2.1 | `pilot_budget.json` 0.6548. The §3.7 / §3.10(a) / §3.11 premises at N = 2048 are out of scope and unchecked. |
| §5 line 127 | **holds after a stated correction** | G1. |

### 2.3 `IBE_BURN.md` 4g
| Item | Verdict |
|---|---|
| Withdrawn figures, corrected Chernoff and Gaussian-tail figures, −152.60 | **holds** |
| "the admitted law is the proposal law conditioned on solvability and C0-C3 only" | **holds after a stated correction**: add invertibility of g (E1); "only" should not be read as platform-independent. |
| Reproduced candidates; 16 + 8 fresh keys, no setup refusal; 0 errors in 2,621,440 fresh-key bits | **holds** |
| "The exact solver took 17 to 22 s where P1's took 137 to 168 s" | **holds** as a record of four runs; needs "four paired runs, three keys, one machine" (G2). |

### 2.4 Specific questions
- **P1 files other than the withdrawn column untouched?** **Holds** relative to `91aabc9`: the diff touches only `PILOT_N2048.md` (column removed, correction note, new §9), `pilot_budget.py` / `.json` (third figure removed, nothing else), `IBE_BURN.md` (4g added); `n2048.py`, `fail_2048.py`, the certificates and all P1 result files are byte-identical. Relative to the P1 tag the statement needs rewording (P1). Whether the remote tags were moved cannot be seen from a clone.
- **Fresh and regression keys kept apart?** **Holds.** Disjoint seeds, separate files (`p2_fresh_*`, `p2_regress_*`), separate table rows; the 2,621,440-bit total is fresh keys only. Pooled statements (largest residual, width margin, "tightest key") say what is pooled.
- **Anything called proved, certified or secure that is only a finite run?** **None found.** "certificate" is used only for the C0–C3 programs and §3.7; §9 says its figures are not security statements. The nearest overstatement is "valid upper bound" for non-interval float64 (G3) and line 127 (G1).

## 3. What was derived, read, not checked
**Derived / run by me:** the shared-coin bound and all Part 1 numbers; shift bounds for rep 1 and rep 2; uniqueness proof and small-degree test; admitted law; five solver runs with P1 comparison; seven setup runs; recomputation of every archived table cell; re-run of `fail_2048_k.py`.

**Only read:** `adjdet` / `projection` at degree 2048 (run, not proved by test beyond its own assertions); the linearised Gaussian-tail code; IBE_BURN.md 4b, 4c(b) (the comparison lemma was used, not re-proved); `tree_cert.py`, `centre_cert.py`, `extract_e1.py`; archived stored-key comparisons; P1's old decryption regression.

**Not checked:** Decision-NTRU and ring-LWE hardness; the outer theorem; the §3.7 per-call certificate and the Rényi transfer premises (§3.10(a), §3.11) at N = 2048, hence the validity of the (·R)^(512/513) step itself; keeping η at N = 2048; any Astra figure or derivation (not archived); interval-arithmetic validity of the float64 bounds; the falcon.py revision the author used; the machine-state column; constant-time or deployment properties; any parameter choice.
