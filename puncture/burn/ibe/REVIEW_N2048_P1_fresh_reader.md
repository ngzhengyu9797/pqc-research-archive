# Fresh-reader audit: N = 2048 bounded generator and C0–C3 pilot, tag `ibe-n2048-pilot-p1`

Tag commit `21dc98d`, compared against `04bdfc7`; directory `puncture/burn/ibe`; falcon.py at `5145a81`.
This is an AI reading with independent re-computation. It is not a human cryptographic review, and nothing in it
supports adopting an N = 2048 parameter. Out of scope as instructed: Decision-NTRU / ring-LWE hardness, the outer
theorem of §3.2, parameter choice.

Verdict vocabulary: **holds**, **holds after a stated correction**, **does not follow**.
Evidence labels: *derived* = I derived or ran it myself; *read* = I only read it; *not checked*.

## 0. Order of work and deviations

Part 1 was written to a file with a UTC timestamp (reproduced unchanged in the appendix) before I opened
`PILOT_N2048.md`, `IBE_BURN.md` §4f, `FEASIBILITY_N2048.md` §5, any archived `extract/pilot_*.json`,
`extract/pilot_logs/` or any `REVIEW_*.md`. I did not open any `REVIEW_*.md` at all. Deviations:

1. The docstrings of the code under review (which I was allowed to read) state some pilot values: the limit rule,
   "107 in place of 75", the capacity model. My items 4 and 6 were computed from my own scripts, but I had seen these.
2. `pilot_setup.py fresh` writes its JSON into `extract/`. My three files (`…_770001/2/3.json`) were the only
   `pilot_*.json` I read before Part 1 was written; I then moved them out. A directory listing showed me the names
   (not contents) of the archived files.
3. Before Part 1, I read the headings of `FEASIBILITY_N2048.md` and §§3.7, 3.10, 3.11 of `IBE_BURN.md` (background).
4. No repository file was modified, nothing committed, pushed or tagged.

## 1. Summary of verdicts

| # | Item | Verdict |
|---|---|---|
| P1 | Exact degree-4 step, `projection`, `reduce_exact`, `adjdet` | holds |
| P2 | Stall reproduced; exact step; f G − g F = q; residual 0.4871 | holds |
| P3 | "Stalled candidate is F1's" | holds (by determinism; F1 archived no hash of it) |
| P4 | PILOT §1 description of what the binary64 loop does | holds after correction (E2) |
| P5 | Admitted-law statement, PILOT §2 | holds after correction (G1–G3) |
| P6 | Limit rule 4 + ⌊gap/16⌋ and its stated rationale | does not follow (E2, E3) |
| P7 | Refusal table, certificate table, extraction, decryption tables (§3) | holds |
| P8 | Sentence on q = 8,380,417 passes ("6 at 512 … slack 231") | does not follow (E1) |
| P9 | "Regression keys … F1's keys"; "reproduces F1's key bit for bit" | does not follow (E4) |
| P10 | "C2 margins are thin … refusals should be expected in a larger sample" | does not follow as argued (E5) |
| P11 | Pool budget, 4,096 calls (§4), transferred failure bounds, underflow | holds (conditional, as the text says) |
| P12 | F1 corrections: capacity, estimator gap (§5) | holds (one wording defect, D3) |
| P13 | Support count < 2^−15275 (§6) | holds |
| P14 | `IBE_BURN.md` §4f | holds after correction (inherits E2) |
| P15 | Diff does not weaken the N = 1024 document | holds (one gap, G2) |
| P16 | No residual N = 1024 constant affecting an N = 2048 result | holds (label defects only, D1) |

## 2. Errors

**E1. PILOT §3, sentence under the reduction-passes table (q = 8,380,417).** "at most 2 passes at degree 8, 6 at
512, 462 at 1024 (slack 231)". The archived JSON gives 26 passes at degree 512 (seed 2026121458; the next largest
is 6) and a smallest slack of 228 at degree 1024 (same seed: gap 10,835, 453 passes, limit 681). First wrong step:
the maximum and the minimum were not taken over all eight files. *Derived from the archived JSON.*

**E2. PILOT §1–§2 and §4f: what the binary64 loop does at degrees other than 4 is misdescribed.** The text says the
loop "diverges" at degree 4, and that one replay shows "the binary64 failure is not confined to degree 4". My run
of the unmodified loop on the F1 candidate (appendix, item 2) and the archived statistics show something stronger:
at every degree from 8 to 512, on every archived key, the loop exits after 0–3 passes (rarely more) with k = 0 while
(F, G) is still thousands of bits larger than (f, g). On the F1 candidate the exact projection residual after the
loop "finished" is about 2^22158 at degree 2, 2^5551 at degree 8, 2^8342 at 16, 2^9750 at 32, 2^10446 at 64. In
all 24 fresh keys the entry gap grows by exactly the size of the new (f, g) from one degree to the next (for
example 5,808 → 8,720 → 10,184 → 10,904 → 11,264 → 11,448 → 11,539 → 11,563 bits), which is what an unreduced input
produces. All of the reduction is done at degree 1024 (453–485 passes) and 2048. This is harmless for C0 (the
equation is kept at every degree and checked exactly) but it means: (a) "Reduction at degree n ≥ 8: falcon.py's
binary64 loop" does not reduce at 8 ≤ n ≤ 512; (b) the "smallest slack" row at degrees 16–512 measures nothing;
(c) §4f's "binary64 reduction at degree 4 diverges" reads as the only failure. *Derived (own run on one candidate;
gap pattern from archived JSON for the rest).*

**E3. PILOT §2: rationale of the limit, and the reading of the one refusal.** "each pass can remove at most about
53 bits, so ⌈gap/53⌉ passes are necessary, and 4 + gap/16 allows about 3.3 times that." Against the archive: where
the loop does reduce (degree 1024) it removes about 24 bits per pass (gap 10,835–11,595, 453–485 passes), so the
limit allows a factor 1.5, not 3.3 (smallest slack 228 of 681). Where it does not reduce (degrees 8–512) the
"necessary" count is never reached and the limit bounds something unrelated to success. For the refused candidate
(seed 2026121409, proposal 43) I ran `pilot_solver.py 2026121409 --nolimit` at q = 16,760,833: the unmodified
binary64 loop uses 745 passes at degree 8, exits unreduced like every other key, and the key completes with
f G − g F = q and max |F|, |G| = 3,414, 3,095, the same as the archived exact-step result. So rule (e) rejected a
candidate that falcon.py's own loop solves; PILOT says only that "an exact solver would accept" it. First
unsupported step: treating a pass count at degrees 8–512 as evidence about reduction. *Derived.*

**E4. PILOT §3 "Regression keys (existed before the pilot; F1's keys, plus the two seed-2026121304 keys)" and §1
"the exact step reproduces F1's key bit for bit" (seed 101).** The archive does not support that seeds 101–103
(q = 16,760,833) and 2026121301 (q = 8,380,417) are F1's keys. F1's archived keys record 39 and 79 proposals
(`feas_2048_q16760833.json`), 69 (first-run log), and 17, 1, 34 (`feas_2048_q8380417_keys.jsonl`); the regression
keys record 12, 37, 31 and 195. I replayed the proposal streams: for seeds 101–103 the first norm-passing proposal
is 12, 37, 31 without `feas_2048.py`'s two preliminary draws and 11, 105, 30 with them; neither matches F1's
counts. The regression keys are therefore outputs of the pilot's own generator on `default_rng(seed)`; only
`-2026121304` is tied to F1. No F1 key, or hash of one, is archived at N = 2048, so "bit for bit" cannot be checked;
what the archive shows is that seed 101 gives the same C3 bound (−25.6322) and max |F|, |G| (3,193, 3,016) with
exact reduction at degrees {2, 4} and at {4} only. First unsupported step: the identification with F1. The
regression and fresh sets are otherwise kept apart in every table. *Derived (stream replay) and read (JSON).*

**E5. PILOT §3 "The C2 margins are thin … so refusals should be expected in a larger sample."** The two margins
are one quantity, and it is the norm-test margin, not a property of the box. Leaf widths pair up with product
(1.17 η)² = 2.30726, so max width = 2.30726 / min width, and min width − η = η (1.17 √q / gs_norm^½ − 1): for my
seed 770003, gs_norm / T = 0.99808 gives 0.00125, as measured. Since the proposal is already conditioned on the
norm test, the margin is ≥ 0 by construction and takes values down to 0; a C1/C2 refusal needs the key to fall in
the shell of relative width 2^−21 between T and fl(1.17² q), or a binary64 width error above 2^−24 (observed
2^−42.7 or better). Comparing 0.0008 with the box width 0.479 is not meaningful. The margin that can plausibly bind
is C3: worst 2^−24.79 against 2^−23, with a 1.8-bit spread across 16 keys. First wrong step: reading distance to
the box edge as distance to refusal. *Derived; the shell probability itself was not estimated.*

## 3. Gaps

**G1. Admitted-law statement (PILOT §2) is incomplete.** "All tests are deterministic functions of (f, g)" holds
only on a fixed platform: the norm test, the reduction passes and C2/C3 run in binary64 with FFT roots from
`cmath.sqrt`, and the proposals come from numpy's normal generator. My reproduction of the F1 candidate agrees with
the archived one in every pass count and in (F, G), but `gs_norm/q` differs in the last digits
(1.3662181358059615 here, …642 archived), so the dependence is visible. `IBE_BURN.md` §3.9(f) says "on the specified
platform"; PILOT drops it. Also missing from the list (a)–(e): `except ValueError` in `keygen_bounded` catches every
ValueError and logs it as "gcd" (a NaN quotient in `int(round(…))` would land there); C1 uses
T = fl(1.17² q)(1 − 2^−21), stricter than (a); other exceptions (OverflowError from an infinite quotient,
ZeroDivisionError in `div_fft`, AssertionError in `projection`) abort the run instead of refusing, so the law is
conditional on no abort. None of these occurred in any archived or own run. *Derived from the code.*

**G2. Two generators.** `pilot_setup.py` treats an AssertionError in setup as a refusal and redraws;
`extract_e1.keygen_certified` (the generator of §3.9(f)) catches ValueError only. The admitted law of the pilot is
that of `pilot_setup.py`, which PILOT does not say. No such refusal occurred. *Derived from the code.*

**G3. Refusal reasons of the regression keys are not archived**, only `raw_proposals`. I regenerated seed
2026121301 at q = 8,380,417: 192 norm, 2 gcd, 1 ok, no limit refusal. For 101, 102, 103 the first norm-passing
proposal equals `raw_proposals`, so there were none. Not checked: 2026121304 without the preliminary draws. The
runs with `--nolimit` "used once, to choose LIMIT" (docstring of `pilot_solver.py`) are not archived either.

**G4. Exact reduction at degree ≥ 8** rests on one input (stated in §7) plus my 90 random small cases for `adjdet`;
there is no proof that det > 0 and the assertions cannot fail on admissible input beyond the argument in the code
comment (norm of a totally positive element), which I accept for self-adjoint D.

**G5. Width constant.** η = 1.298280334344292 is Falcon's smoothing value for Z^2048 (N = 1024); the same formula
at N = 2048 gives 1.3117 (F1 used that value; the pilot does not). §3.7 and §3.11 do not use a smoothing
parameter, so the budget of §4 is unaffected. Whether any out-of-scope step (the forward law against uniform
targets in §3.2/§3.3) needs it at N = 2048 was *not checked*; PILOT states the choice but not this consequence.

**G6. Pooled refusal bound.** "11.7% (95%)" pools two different key laws; separately it is 17.1% (16 keys) and
31.2% (8 keys). Arithmetic correct.

## 4. Presentation defects

- **D1.** `centre_cert.py` reports `"c(1024) / u"` and `"rho(1024) / u"` at N = 2048; the values are c(2048), rho(2048)
  (6.889, 83.02; the N = 1024 archive has 9.318, 76.13). Labels only; the bound uses the right values.
- **D2.** PILOT §7 says `tree_cert.py`, `centre_cert.py`, `extract_e1.py` are "loaded by source substitution". Only
  `extract_bench.py` is substituted (N, Q, hash mask); the others are imported unmodified and take N, Q from it, as
  the docstring of `n2048.py` says.
- **D3.** F1 §5 (corrected text) says the four slots are "independent and uniform" and gives 1 − (1 − 4/S)^m. That
  formula is for four distinct slots; independent draws give 1 − (1 − 1/S)^{4m}. The difference is in the sixth
  digit, and the fourth power is likewise an approximation (exact value differs in the fourth to fifth digit).
- **D4.** Bit sizes in PILOT §1 ("38,800 to 5,568 bits") are falcon.py's 8-bit-rounded sizes; exact maxima are
  38,798 and 5,565. The table row uses exact bit lengths. Mixed units.
- **D5.** F1 lines not touched by the diff still say that C0–C3 and the transfer do not exist at N = 2048 (§2 "What
  these are not", §4); consistent with "nothing adopted", but now out of date relative to §4f.
- **D6.** §3.10(b) of `IBE_BURN.md` still says "at most ten levels … 75 p" (disclosed in PILOT §4).

## 5. Part 2 detail: every table and claim of `PILOT_N2048.md`

| Claim | Source checked | Result |
|---|---|---|
| §1 stream: `default_rng(2026121304)` after two integer draws, proposal 101 first to pass | own replay; `feas_2048.py` line 31 draws exactly these two vectors and nothing else before `keygen` | holds |
| §1 table of bits by pass (38,798 … 40,333) | own run: 38,798 at 0, 39,821 at 20,000 (between the archived 39,310 and 40,333, same slope); `repro_stall_f1.json` | holds |
| "denominator ranges from 3.9 to 2.2·10^30"; "diverges rather than cycles" | own run: 3.915, 2.186e30; no repeated state in 20,000 passes | holds |
| exact step 38,800 → 5,568 bits, residual 0.4871, f G − g F = q, max 2,491 / 2,310 | own run: residual 0.4870566791443398, identical maxima | holds |
| C3 2^−26.4179 on that key; seed 101 C3 −25.632 | archived regress JSON | holds (read) |
| "equal Astra's", "Astra: −26.418 / −24.970", "confirms Astra's figure" | Astra's files are not in the archive | not checked |
| §2 generator steps 1–4 | code | holds, with G1, G2 |
| one refusal by (e): seed 2026121409, proposal 43, degree 8, limit 366; 745 passes, 8,745 vs 2,944 bits, 2^5812; exact 2,943 bits, 0.355 | `deg8_2026121409_43.json`; own `--nolimit` run gives 745 | holds; reading corrected by E3 |
| §3 refusal table (905 / 885 / 0 / 3 / 1 / 16 / 0 / 16; 341 / 329 / 0 / 4 / 0 / 8 / 0 / 8) | recounted from the 24 fresh JSON | holds; no unreported refusal in the fresh sets |
| certificate table, four rows | recomputed from JSON | holds, all twelve figures |
| reduction-passes table, q = 16,760,833 | recomputed | holds |
| sentence for q = 8,380,417 | recomputed | E1 |
| extraction table (151 / 160 ms, 3,778 / 3,794, 3,647 / 3,670, 472.2 / 455.9 MiB, 5.5 / 5.8 h, 139–173 / 136–185 s, 18–25 s) | recomputed | holds |
| decryption table (bits, 0 errors, 0.490 / 0.641 / 0.727; ciphertext sizes) | recomputed; sizes re-derived | holds |
| §4 budget table, both columns | own computation (item 4) and `pilot_budget.json` | holds |
| transferred failure bounds | arithmetic recomputed from the forward values in `fail/fail_2048.json` (those values only read) | holds |
| underflow 106.84 < 107, 74.84 < 75, 107·1.01·p < 2^−1004 | own computation; 1 + c(n) < 1 + 2^−49 still true (c ≤ 9.32 u) | holds |
| §5 capacity 63.21%, 15.97%; F1 table | own derivation (item 6) | holds |
| §5 estimator gap 68.92–114.58 (and 7.20–46.68 vs ML-KEM-1024) | recomputed from F1's table; Sage outputs not re-run | holds |
| §6 support count | own bound (item 7) and re-run of the script; 355/113 and the decimal for e are upper bounds as required | holds |

Words "certified", "proved", "general": PILOT does not call any finite run a proof. C0–C3 are per-key checks
(C2, C3 in interval arithmetic), and their meaning at N = 2048 rests on §3.8–§3.10 not re-proved there, which §4
and §7 state. The JSON field `"certified": true` comes from the N = 1024 code and carries that condition.

Diff against `04bdfc7`: besides the new files it changes F1 (two corrections, both right), adds §4f, and extends
one docstring in `centre_cert.py`. No N = 1024 statement, constant or archived result is altered; `centre_cert.py`'s
code is unchanged. Source-substituted and imported modules: the remaining literals are the SHAKE output length
`3 * 2048` in `hid` (at N = 2048 it only makes the retry counter fire more often; output still uniform), Rice
parameter sets and `du = 23` in the unused `__main__` blocks, and the labels of D1. None affects a result.

## 6. What I derived, read, or did not check

- **Derived or run myself:** items 1–7 of the appendix; the stream replays of E4; the `--nolimit` replay of E3;
  regeneration of regression key 2026121301; every count and extreme in PILOT §3 from the archived JSON; the
  arithmetic of §4–§6.
- **Only read:** §§3.7, 3.10, 3.11 of `IBE_BURN.md` (the per-call bound is a premise); the forward Chernoff values
  of F1; the archived C3 / tree reports of the pilot keys; `pilot_deg8.py`'s archived output.
- **Not checked:** anything attributed to Astra; the proofs of §3.8–§3.10 at N = 2048; the Sage estimator runs;
  timings beyond my three runs (mine: 97–99 ms per extraction, 78–81 s per key, on a different machine); fresh runs
  at q = 8,380,417; other platforms; the probability of a C1/C3 refusal; all `REVIEW_*.md` files (not opened).

---

# Appendix: Part 1 as written before Part 2

## Part 1 results (own derivations and runs) — written 2026-12-14 03:03:15 UTC

```text

Tag ibe-n2048-pilot-p1 = 21dc98d; falcon.py 5145a81. Written before opening PILOT_N2048.md, IBE_BURN.md 4f,
FEASIBILITY_N2048.md section 5, any archived extract/pilot_*.json, extract/pilot_logs/, REVIEW_*.md.
Deviations: (a) I read the docstrings of the code files under review (allowed), which state some pilot values
(e.g. "107 in place of 75", the limit rule, capacity model). (b) FEASIBILITY_N2048.md: headings only so far.
(c) my own fresh runs wrote pilot_fresh_q16760833_77000{1,2,3}.json into extract/; I read only those and moved them out.

### 1. Exact reduction in Z[x]/(x^4+1)
k = round(A D^-1), A = F f* + G g*, D = f f* + g g*, * = x -> x^-1 (a0, -a3, -a2, -a1).
D is self-adjoint: D = d0 + d1 (x - x^3) (d2 = 0, d3 = -d1). (x - x^3)^2 = 2, so
D^-1 = (d0 - d1 (x - x^3)) / (d0^2 - 2 d1^2); det = product of the two real embeddings d0 +- sqrt2 d1 > 0 when (f,g) != 0 in
every embedding. k_i = floor(num_i/det + 1/2); (F,G) <- (F,G) - k (f,g). To verify: D form; D*adj = det exactly; det > 0
(else floor rounding direction flips); half-up rounding; sign of subtraction; residual A'D^-1 in [-1/2, 1/2) coefficientwise.
n2048.projection / reduce_exact: agree (n = 4 branch asserts the form, asserts D adj = det, det > 0; _rdiv = floor((2a+d)/(2d))).
adjdet (general degree): D(x)D(-x) is even, recursion on the half-degree ring, adj = D(-x) * up(adj'), gcd cancelled, sign fixed.
Correct; "det" returned is det / gcd, not the norm (harmless: only adj/det is used). Test item1.py: 90 random cases,
n = 2..32, against an independent rational Gaussian-elimination inverse: quotient, k, outputs and residual all agree.
Remark: a zero det raises AssertionError, which keygen_bounded does not catch (unreachable after the invertibility tests
only if f, g have no common complex root; not an issue over Q for f invertible mod q).

### 2. falcon.py solver, N = 2048, q = 8380417, rng 2026121304 after two integer draws
Candidate = proposal 101 (first passing the norm test), gs_norm/q = 1.36622, |f|^2+|g|^2 = 11280798,
sha256 812237ba...64179. reduce() re-implemented operation for operation with a pass counter (cap 20000 at degree 4, 10^6 above).
degree: passes, exit, bits(F,G) in -> out, [bits f,g]
   2:   1, k = 0, 33237 -> 33236 [11078]   NOT reduced (exact residual max|A/D| ~ 2^22158)
   4:   cap hit at 20000, no exit; bits 38798 -> 39821 (growing ~1 bit / 20 passes; no repeated state); binary64 D spans 3.9 .. 2.2e30
   8:   5, k = 0, 8365 -> 8353 [2802]      NOT reduced (residual ~2^5551)
  16:   1, k = 0, 9748 -> 9748 [1403]      NOT reduced (~2^8342)
  32:   0, k = 0, 10450 [702]              NOT reduced (~2^9750)
  64:   0, k = 0, 10797 [352]              NOT reduced (~2^10446)
 128:   1, 10971 -> 10970 [177]; 256: 0, 11058 [88]; 512: 13, 11101 -> 11001 [43]   (not reduced)
1024: 459 passes, 11022 -> 23 bits; 2048: 1 pass, 34 -> 12 bits.
So the binary64 loop does not "reduce" at degrees 2..512: it exits with k = 0 on an unreduced pair (silent), and at degree 4
it never exits. All real reduction happens at degree 1024. Exact step at degree 4 (on the degree-4 input): max|k| 33286 bits,
(F,G) 38798 -> 5565 bits, projection residual max |A'/D| = 0.4870566791443398 <= 1/2. Continuing with the unmodified loop:
f G - g F = q holds exactly at N = 2048; max|F|,|G| = 2491, 2310; max|f|,|g| = 165, 179.

### 3. Law of admitted keys
Proposal: f, g iid rint(N(0, 1.17^2 q/(2N))) (rounded continuous Gaussian, not Falcon's table sampler). Output law = proposal
law conditioned on the event E(f,g) =
 { binary64 gs_norm <= fl(1.17^2 q) } and { f, g invertible mod q } and { ntru_solve raises no ValueError: gcd of resultants = 1,
 and any other ValueError, all logged as "gcd" } and { no ReduceLimit at any degree >= 8 } and { setup returns: C0-C3 true, no
 ValueError, and in pilot_setup.py also no AssertionError }.
(F, G) = deterministic function of (f, g); proposals are iid from one rng and no state feeds back, so rejection gives exactly
the conditional law, PROVIDED every refusal is a function of (f,g) alone. It is, up to: the platform (binary64 FFT with roots from
cmath.sqrt, numpy normal, mpmath), and uncaught exceptions (OverflowError from int(round(inf)), ZeroDivisionError in div_fft,
AssertionError in projection) which abort the run rather than refuse; a NaN quotient raises ValueError and is logged "gcd".
"seed" passed to setup is a label only. pilot_setup catches AssertionError as a refusal, extract_e1.keygen_certified does not:
two slightly different generators.
C1 uses T = fl(1.17^2 q)(1 - 2^-21): excludes a thin shell the generator accepts. C2 upper box end is implied by the lower end
up to rounding (paired leaf widths multiply to (1.17 eta)^2 = 2.30726; 2.30726/eta = 1.77717 < 1.7773), margin 1.3e-4.
Limit rule 4 + gap//16: not derived from anything; a heuristic. Observed passes at degree 1024: 459-483 for gap ~11000-11560
(~24 bits/pass, limit allows 16 bits/pass: factor 1.5). At other degrees the loop exits after 0-13 passes without reducing,
so the limit there constrains nothing. It rejects: stalls/cycles and slow convergence at degree >= 8. It does not detect the
silent non-reduction; harmless for correctness (C0 exact, final size checked by C3) but the law statement must say that E is
defined by this platform-dependent program, not by a mathematical property.

### 4. Pool budget (premise ln R_513 <= 4.757092411243042e-12 per call)
calls 4096 x 131068 = 536,854,528. Sampler: 2.55386660109e-3 = 65.378985 % of 2^-8.
Exact recursion vs forward law: per call |ln ratio| <= -ln(1 - eps), eps = 2x/(1-x^3), x = exp(-2 pi^2 tau^2),
tau = eta/(1+2^-24): eps = 7.10545553924e-15 (checked by direct theta summation); per extraction <= 2.91039458887e-11
(root term with sigma: ~1e-10^8, nil); pool 3.81459597974e-6.
Total 2.55768119707e-3 = 65.47663864 % of 2^-8 (log2 -8.6109), factor exp = 1.00256095. Per extraction 1.95141544623e-8.
Per-call target 2^-8/(pool calls) = 7.276179666e-12; bound/target 0.65379. At N = 1024 the same was 1.2769e-3 (32.7 %).
N-dependence: 3.7 per-call bound: none (one-dimensional, box/tolerances only) - but eta = 1.29828 is the smoothing value for
Z^{2048} at eps = 2^-36; for Z^{4096} the same formula gives 1.3117, i.e. eta is NOT eta_eps(Z^{4N}) for the same eps at
N = 2048 (matters for the forward law's own closeness-to-ideal argument, wherever 3.x uses it; premise here).
3.10(a): N enters through the number of levels (11), bounds on target/centre magnitudes (C3 is re-run per key, so key-dependent
part is checked, the analytic constants c(n), rho(n) are recomputed for n up to 2048). 3.11: N enters only as the count 2N
of calls and in pool composition. 3.10(b) underflow: sum_{j<11} (sqrt2 (1+2^-49))^j = 106.840620434 (< 107);
ten levels 74.8406204336 (< 75); 107 * 1.01 * 2^-1011 < 2^-1004.

### 5. pilot_setup.py fresh, q = 16760833, 64 identities, seeds 770001, 770002, 770003
seed    C0 C1 C2 C3  proposals: reasons                 setup refusals  extract mean/median/max s   id key bytes (Rice k=12) mean/max
770001  T  T  T  T   56: 54 norm, 1 gcd, 1 ok           0               0.0968 / 0.0957 / 0.1049    3778.1 / 3789
770002  T  T  T  T   18: 17 norm, 1 ok                  0               0.0977 / 0.0963 / 0.1150    3778.1 / 3792
770003  T  T  T  T   46: 45 norm, 1 ok                  0               0.0986 / 0.0959 / 0.1990    3777.8 / 3791
No reduce-limit, no invertibility refusal. Keygen 78-81 s, setup 11.6-11.9 s. Width relerr log2 -44.8/-43.8/-44.1; centre bound
log2 -25.98/-25.16/-25.33 (needs <= -23). Margins: min width - eta = 0.0050/0.0095/0.0012. Degree-1024 passes 483/482/482 (limit 725-726).
Preimage relation exact for all 64 ids; decrypt 0 bit errors in 16384 bits per config (worst noise/(q/4) 0.56-0.60 config 1,
0.45-0.50 config 2) - finite runs, say nothing about tails. Pool 131072: ~472.2 MiB, ~3.5-3.6 core-hours (Python).

### 6. Offline capacity, S = 131072
Four distinct uniform slots per message: E[fraction spent] = 1 - (1 - 4/S)^m. Four independent: 1 - (1 - 1/S)^{4m}. Both ~ 1 - e^{-4m/S}.
P(next message finds all four spent) ~ p^4 (exact inclusion-exclusion differs in the 4th-5th digit).
m      fraction   P(all four spent)   P(at least one spent)
4096   0.11750    1.906e-4            0.3935
8192   0.22120    2.394e-3            0.6321
16384  0.39347    2.397e-2            0.8647
32768  0.63212    0.15966             0.9817
65536  0.86467    0.55898             0.99966
(S = 65536, m = 16384: 0.63212, 0.15967.)  NOT m*4/S: at m = S/4 only 63 % of slots are spent.

### 7. |supp(h)| / |R_q^x|
q = 1 mod 4096, so |R_q^x| = (q-1)^2048. h = g/f is determined by (f,g) in Z^4096 with |(f,g)|^2 <= floor(1.17^2 q), and
(f,g) -> +-x^i (f,g) gives 4096 pairs with the same h. #points <= min_s e^{sR} theta3(e^-s)^4096.
q = 16760833: log2 #points <= 33885.80; log2 (q-1)^N = 49149.11; ratio <= 2^-15263.3 (2^-15275.3 with rotations).
q = 8380417:  log2 #points <= 31837.80; log2 (q-1)^N = 47101.11; ratio <= 2^-15263.3 (2^-15275.3).
(max-entropy bound: -15263.27 / -15263.23; cruder ball-volume bound: -15230.8 / -15214.6.)
```
