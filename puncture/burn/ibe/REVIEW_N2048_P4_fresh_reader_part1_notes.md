# Part 1 notes — frozen before opening PILOT4_N2048.md, IBE_BURN.md §4i, or any p4_* / setup_v1 / c2_* / rice_2048 file

Reader: an AI reader (Devin), not a human cryptographer. Files read for Part 1: the brief (db5825c), `extract/n2048.py`,
`n2048_p2.py`, `n2048_p3.py`, `tree_cert.py`, `centre_cert.py`, `extract_e1.py`, `extract_bench.py`, `p3_setup.py`,
`extract/p3_trial/*.json`, falcon.py 5145a81 `ntrugen.py`. Own code: `part1/*.py` (attached list at the end).
Environment: Python 3.10.12, NumPy 2.2.6, mpmath 1.4.1 (and 1.3.0 for a semantics cross-check). No Sage.

R = Z[x]/(x^N + 1), N = 2048; R is the ring of integers of Q(ζ_4096), a Dedekind domain. N(·) is the absolute norm R → Z.

## 1(a) Prime 2

Mod 2, x^N + 1 = (x + 1)^N, so R/2R = F_2[x]/(x+1)^N is local: there is exactly one prime 𝔭 = (2, x + 1) above 2,
with R/𝔭 = F_2 and the residue map a ↦ a(1) mod 2. Hence a ∈ 𝔭 ⇔ a(1) even ⇔ N(a) even (N(a) = ±|R/aR| and 𝔭 is the
only prime of 2-power norm).
If f(1) and g(1) are both even then f, g ∈ 𝔭, so fG − gF ∈ 𝔭 for all F, G, while q odd ⇒ q ∉ 𝔭. So fG − gF = q has no
solution. Conversely the prime 2 is not an obstruction when at least one of f(1), g(1) is odd.
General criterion: fG − gF = q is solvable ⇔ q ∈ (f, g). Since q ≡ 1 mod 4096 (16760833 = 4092·4096 + 1), (q) is a
product of N distinct degree-1 primes, so the equation is solvable ⇔ (f, g) is a squarefree product of primes above q
(including (f, g) = R). (f, g) = R is sufficient, not necessary.

## 1(b) Why the solver refuses, and a transformation

The recursion replaces (f, g) by the relative norms down to Z, where it runs xgcd on (N(f), N(g)) and raises ValueError
unless the gcd is 1 (falcon.py `ntrugen.ntru_solve`, base case). gcd(N(f), N(g)) = 1 ⇒ (f, g) = R, but not conversely:
a rational prime p may divide both norms through two *different* primes 𝔓 ∋ f, 𝔔 ∋ g above p.

Transformation. Pick t ∈ Z with gcd(N(f), N(g + t f)) = 1; solve f G' − (g + t f) F' = q; return F = F', G = G' − t F'.
Proof of correctness: f G − g F = f G' − t f F' − g F' = f G' − (g + t f) F' = q. (Then reduce (F, G) against the
original (f, g); reduction subtracts k·(f, g) and preserves the equation.)
Proof that t exists when (f, g) = R. Let p | N(f). For a prime 𝔔 | p:
 - if f ∈ 𝔔 then g ∉ 𝔔 (coprime), so g + t f ≡ g ≢ 0 mod 𝔔 for every t;
 - if f ∉ 𝔔 then g + t f ∈ 𝔔 ⇔ t ≡ −g/f in R/𝔔 = F_{p^d}; at most one residue of t mod p (none unless −g/f ∈ F_p).
 So the bad residues mod p number at most (#primes above p) − 1 (at least one prime above p contains f).
 p = 2: one prime, it contains f, no bad residue. p odd, d = ord(p mod 4096) (a power of 2), #primes = N/d.
 d = 1: p ≥ 4097 > 2047. d ≥ 2: v_2(p² − 1) = 14 − log2(d)... precisely p ≡ ±1 mod 2^(13 − log2 d)/2·… ; in every case
 p ≥ 4096/d − 1 > 2048/d − 1 ≥ #bad. So a good residue mod p exists for every p | N(f); CRT gives t, and then no prime
 above any p | N(f) contains g + t f, i.e. gcd(N(f), N(g + t f)) = 1.   ∎
 (Weak point I did not tighten: the inequality p ≥ 4096/d − 1 for d ≥ 2; it follows from p^d ≡ 1 mod 2^12 with d = 2^k
 ⇒ v_2(p² − 1) ≥ 13 − k ⇒ p ≥ 2^(12−k) − 1.)
 In practice the first t = 1, 2, … almost always works (each p | gcd is large or has few primes).
 Symmetric variant: f' = f + t g. The pair law changes (g' is not from the proposal law), but (f, g) and the final
 (F, G) after reduction are those of the original pair, so the *key* is unchanged up to the choice of (F, G) mod (f, g);
 after exact Babai reduction the result should coincide with what a direct solve would give when both exist
 (checked on one pair, below).
Not covered: (f, g) ≠ R but q ∈ (f, g) (common primes above q only). Then no t helps (the common prime stays); the
norm-descent solver cannot solve those at all without dividing out the common ideal. Such pairs are also the ones with
f, g both non-invertible mod q at a common NTT point — `keygen_bounded` rejects "f not invertible" earlier.

Experiment (`part1/q1b_transform.py`, falcon.py 5145a81 solver + n2048_p2 exact reduction, own exact multiplication):
 - seed 2026121668 proposal 2: gcd of norms 12289, direct solve refused, t = 2 solves; fG − gF = q exact before and after reduction.
 - seed 2026121858 proposal 1: gcd 147457, direct refused, t = 1 solves; exact.
 - seed 2026121602 proposal 22 (gcd 1): direct and transformed (t = 1) give the same reduced (F, G).

## 1(c) Classification of archived "gcd" refusals (`part1/q1c_classify.py`, output `q1c_classify.json`)

All 299 archived `p3_trial/first_*.json` logs replayed (proposals regenerated from the seed with the law in
`n2048.keygen_bounded`; reasons compared with the archived list). For every proposal logged "gcd": own field-norm
recursion, integer gcd of the norms, factorisation of the gcd, and for each prime p of the gcd the polynomial
gcd(f, g, x^N + 1) over F_p.
 - 113 "gcd" refusals in total.
 - 101: f(1), g(1) both even → unsolvable (1(a)). In all of them the odd part of the gcd, when present, had no common prime ideal.
 - 12: norms share only odd rational primes and gcd(f, g, x^N+1) mod p = 1 for each → (f, g) = R → solvable; the solver's
   refusal is an artefact of the norm test. 1(b) applies.
 - 0 with a common odd prime ideal.
 - 299 accepted proposals: norm gcd 1.
Expected rate check: P(f(1), g(1) both even) = 1/4 of the proposals reaching the gcd step; consistent in order of
magnitude with 101 of ~412 (113 + 299).
Consequence for acceptance: 12 of 311 solvable pairs (299 + 12) are refused by the solver, about 3.9 %.
Caveat: "solvable" here is by the ideal criterion with my own polynomial gcd code; only two of the twelve were actually
solved (1(b)).

## 2 Rice bound (`part1/q2_rice.py`, `q2_rice.json`)

Encoder (`extract_bench.py:119-126`): per coordinate 1 sign bit + 12 low bits + (|s| >> 12) zeros + 1 one; pad to a byte.
bits = 14·2048 + U = 28672 + U, U = Σ ⌊|s_i|/4096⌋; bytes = 3584 + ⌈U/8⌉. bytes > P ⇔ U ≥ 8(P − 3584) + 1.
(Sign bit for x = 0 is 0; −0 does not exist; no dependence on sign otherwise.)
Chernoff: P(U ≥ T) ≤ e^{−λT} M(λ)^2048, M(λ) = E e^{λ⌊|x|/4096⌋}. M bounded above with interval arithmetic (256 bits):
buckets j < 72 summed term by term (x < 294912 ≈ 47.4σ), tail j ≥ 72 bounded by a geometric series
(ρ(x + 4096)/ρ(x) decreasing), denominator bounded below by the partial sum. σ taken as an interval containing both the
binary64 product and the real number. λ optimised numerically; any λ > 0 gives a valid bound.

| P bytes | U ≥ | log2 P_fwd (one key) ≤ | after transfer, one key ≤ | any of 131072 (union of per-key) ≤ | (one transfer on the joint event) |
|---|---|---|---|---|---|
| 3856 | 2177 | −153.207 | −152.909 | −135.909 | −135.938 |
| 3872 | 2305 | −217.434 | −217.010 | −200.010 | −200.039 |
| 3904 | 2561 | −374.879 | −374.148 | −357.148 | −357.178 |
| 3968 | 3073 | −794.701 | −793.152 | −776.152 | −776.182 |

Transfer: log2 P_real ≤ (512/513)(log2 P_fwd + ln R / ln 2), ln R ≤ 1.9514154462340227e-8 (negligible; the exponent
512/513 costs 0.3 to 1.5 bits). Union: + 17 bits. Mean U ≈ 1547.46 (mean length ≈ 3778 bytes).
Assumptions I could not check in Part 1: (1) that the stored vector is distributed as (or Rényi-close at order 513 to)
2048 independent D_{Z,σ} — the real s = (s0, s1) of a preimage sampler is *not* a product of independent coordinates,
and which of s0, s1, or both, is encoded, and with which centre, matters; (2) that R is per key and the 131072 keys'
bound composes by union; (3) coordinates centred at 0. If only the marginals are known and not independence, Chernoff
on the sum does not apply.

## 3 Raise sites when an enclosure is not strictly positive

mpmath semantics (1.4.1 and 1.3.0, `part1/mp_sem.py`): iv division by an interval containing 0 returns [−inf, +inf]
(no exception); iv.sqrt of an interval with negative lower end raises `ComplexResult` (a subclass of ValueError);
mp division of mpf by 0 raises ZeroDivisionError; comparisons with a straddling interval return False/None.

| site | statement | raises when | exception |
|---|---|---|---|
| tree_cert.py:97 | `assert all(LO(x) > 0 for x in w)` | a root w enclosure has LO ≤ 0 | AssertionError |
| tree_cert.py:117 | `(HI(x) - LO(x)) / LO(x)` (mpf) then `mp.log` | a leaf LO = 0 → ZeroDivisionError; LO < 0 → no raise at the division, the max can be negative/inf and `mp.log`/`float` gives a complex or TypeError | ZeroDivisionError / TypeError |
| tree_cert.py:128 | `s = SIG / iv.sqrt(b)` | leaf LO < 0 | ComplexResult (ValueError) ; LO = 0 gives s = [.., +inf], no raise |
| centre_cert.py:35 | `cabs_hi`: `iv.sqrt(x.n2())` (pinned version) | n2 enclosure with negative lower end / infinite | ComplexResult |
| centre_cert.py:49 | `assert LO(nd["minD11"]) > 0` | D11 enclosure LO ≤ 0 | AssertionError |
| centre_cert.py:74 | `iv.sqrt(nd["lam"][k] / IV(min(LO(x) ...)))` | min leaf LO < 0 → ComplexResult; = 0 → [.., inf] | ComplexResult |
| centre_cert.py:74 (same line, `R1 = RHO * iv.sqrt(S1 / nd["minD11"])` is line 73) | sqrt of quotient by minD11 | minD11 enclosure contains ≤ 0 | ComplexResult — NOT in POSITIVITY_RAISE (but :49 asserts first) |
| centre_cert.py:114 | `groot = iv.sqrt(lamroot / minleaf)` | minleaf < 0 | ComplexResult |
| tree_cert.py `tree_` | `g10[i].n2() / d00[i]` | d00 contains 0 → [−inf, inf], no raise; propagates to leaves | none locally |
Other places where non-positivity surfaces only later: every `float(mp.log(max(...), 2))` of a quantity that became
inf/NaN (tree_cert.py:114, 116 and the result lines) — TypeError/ValueError from `float`/`log`, filed "arithmetic
exception"; `min`/`max` over intervals with inf.
`classify` (n2048_p3.py:40-54) recognises: two asserts by source-line prefix of the *last* frame; ZeroDivisionError or
any ValueError (isinstance, so ComplexResult and every other subclass) whose innermost tree_cert/centre_cert frame's
source line starts with one of four prefixes. centre_cert.py:35 and :73 are not listed (a failure there is an
"arithmetic exception", the conservative direction). TypeError at :117 is "arithmetic exception" although the cause is
positivity (conservative).

Misfiling: yes. The test is (type ∈ {ZeroDivisionError, ValueError and subclasses}) ∧ (innermost tc/cc frame line prefix).
It does not look at which statement of the line raised, at the exception's origin module, or its message.
Constructed cases (`part1/q3_classify_case.py`, real certified key first_2026121601, real `e1.setup`, unmodified files,
fault injected from outside):
 1. tree_cert.py:128 holds three statements; the second, `sp = eb.SIGMA / math.sqrt(a)`, is binary64. A ValueError
    raised inside `math.sqrt` (math domain error — what binary64 gives for a < 0, i.e. a *binary64* leaf that is
    negative or NaN while the interval is fine) → filed "refused: positivity", site = line 128.  [observed]
 2. ValueError raised inside `mp.log` called from tree_cert.py:117 → "refused: positivity" expected. [first attempt
    hooked the wrong call and gave "arithmetic exception"; rerun with a frame-number guard in progress at freeze time —
    result recorded in the report, not here]
 3. binary64 ZeroDivisionError on line 128 (`eb.SIGMA / 0.0`) → filed "refused: positivity". [observed]
 Control without injection: "certified".
 Case 1/3 are not purely artificial: a binary64 leaf a ≤ 0 with a positive interval leaf b means the binary64 tree is
 wrong while the exact one is fine — a certification *failure* of a different kind (C2 material), reported as a
 positivity refusal. Either way the key is refused, so the misfiling affects statistics/diagnosis, not acceptance.
 Also: any ValueError raised by a callee (e.g. numpy/falcon code, a KeyError is not, but int() parsing is) reached from
 those four lines is filed the same way.

## 4 Store order

Records: 4 slots per ciphertext, fixed size, in one file. Requirements and order I would demand.

State on disk: header {magic, version, store id, epoch/counter c, state ∈ {IDLE, BURNING(slot list, ct hash)}, checksum},
written in two alternating copies (A/B) each within one sector; record area; each record carries its own checksum and a
"burnt" encoding that is distinguishable from a valid record (e.g. all-zero + flag) so that a torn overwrite is
detectable and re-doable. External anchor: monotone counter c (and MAC/hash of header) kept outside the file.

Decapsulation, under an exclusive lock held from step 1 to step 8:
 1. take exclusive lock (flock/fcntl on the store file or a lock file on the same filesystem); re-read header after the lock; run recovery if state ≠ IDLE.
 2. read the 4 records into memory; verify checksums; compute K in memory (not released).
 3. write intent: header copy with state = BURNING, slots, c+1; fsync (file data). [journal]
 4. overwrite the 4 records with the burnt pattern (in place, same offsets, O_DSYNC or write + fsync).
 5. fsync the file (and fdatasync is enough only if size/metadata do not change — file is preallocated).
 6. re-read the 4 slots from the file (optional, through the page cache it proves little) and check they are burnt.
 7. advance the external anchor to c+1 (durably), then write header state = IDLE, c+1; fsync.
    Order anchor vs header: anchor must not run ahead of a state the file can't reach, and must not lag such that an
    old file passes. I'd do: header BURNING(c+1) synced → records burnt, synced → anchor := c+1 synced → header
    IDLE(c+1) synced → release. On open: file counter < anchor ⇒ rollback detected (refuse). file = anchor, or file in
    BURNING(c+1) with anchor = c (crash before anchor update) ⇒ recover by redoing the burn, then advance anchor.
    file > anchor + 1 ⇒ inconsistency, refuse.
 8. release K to the caller; unlock; zeroise memory (best effort).
Recovery (state = BURNING): redo the overwrite of the listed slots (idempotent), fsync, anchor, header IDLE, fsync.
Never "undo": a key that may have been used must be burnt; K of the interrupted decapsulation is lost (caller must
treat the ciphertext as consumed/failed). Recovery itself must be crash-safe: it only repeats idempotent steps and
changes the header last.
Torn header: two copies with checksums and counters; write the older copy; a torn write leaves the other intact.
If both fail the checksum → refuse (do not guess). Records failing the checksum: treat as burnt/unusable, never as a key;
decapsulation with such a slot fails *after* the same burn sequence (uniform behaviour), otherwise an attacker who can
corrupt records learns which slots are addressed.
Slots already burnt (replayed ciphertext / overlap): decapsulation fails; must still not leak which.

What each needs from the platform:
 (i) "durably overwritten before release": fsync/fdatasync that really flushes the device write cache (FLUSH/FUA honoured;
     on macOS F_FULLFSYNC); in-place overwrite semantics — a filesystem that is not copy-on-write / log-structured /
     snapshotted, no journaling of data to another location, no SSD FTL remapping, no backups, no swap/hibernation image of the
     process memory, no page-cache copies readable later. fsync error handling: after an fsync error the page state is
     undefined (Linux drops dirty flags) → must treat as fatal, never retry-and-release.
 (ii) crash tolerance: atomic sector writes (or checksummed two-copy header), ordered durable writes as above, preallocated
     file so no metadata changes; directory fsync on creation; power-loss behaviour of the device (no torn multi-sector assumption).
 (iii) two processes: a mandatory-in-practice exclusive lock that all decapsulators honour, held across read-compute-burn-
     sync-release; lock that dies with the process (flock/OFD lock), and is reliable on the filesystem (not NFS without
     lockd; flock is advisory — a process that ignores it is not excluded). Lock is on the inode: replacing the file by
     rename breaks it unless the lock file is separate and the store is re-validated after locking (inode check).
     Threads within a process: fcntl POSIX locks are per-process and dropped on any close → use flock/OFD + an in-process mutex.
 (iv) restored old file: needs state *outside* the restorable object that the adversary/restorer cannot roll back with it:
     monotonic counter in TPM NV / secure element / remote service / at least another device. A counter stored next to the
     file on the same filesystem detects only accidental restore of the single file, not a snapshot restore of the volume or VM.

Cannot be achieved by a file-level program at all:
 - physical erasure (FTL remapping, CoW, journals, snapshots, backups, RAID resync copies, hypervisor snapshots, live migration);
 - rollback detection against whoever can restore file and anchor together (VM snapshot) — impossible without a trusted
   monotonic counter outside the snapshot;
 - protection against a process that does not take the lock, or against root;
 - "K never exists before the burn is durable" in the memory sense: K (or the records) are in RAM before the burn; a memory
   dump, swap, or core file exposes them. Only the *release to the caller* can be ordered;
 - exactly-once delivery of K: a crash between durable burn and delivery loses K (at-most-once is the best possible);
 - truthful fsync: the program cannot verify that the device honoured the flush;
 - atomicity of the 4-record burn across a crash without recovery (hence the intent record), and hiding from a disk
   observer which slots were touched (write pattern leaks the slots unless whole-file rewrite).
 - timing: the duration of burn/sync can depend on the slots; "which slot matched" should not influence anything
   observable before release — all 4 records must be burnt regardless of which one decrypts.

## Own files (outside the repository)
part1/q1c_classify.py, q1c_lib.py, q1c_classify.json; q1b_transform.py + 3 json; q2_rice.py, q2_rice.json;
q3_sites.py, mp_sem.py (+ outputs for mpmath 1.4.1 / 1.3.0); q3_classify_case.py, q3_classify_case.json.
