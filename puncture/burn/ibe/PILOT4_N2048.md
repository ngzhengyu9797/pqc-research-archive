# IB-BP at N = 2048: pilot P4 — solver refusals classified, common setup v1, fixed-size records, configuration 2 end to end

2026-12-14. Starts from `b1aff79` (P3 plus its reader corrections). Exploratory: **no N = 2048 parameter is adopted;
N = 1024 row A remains the reference.** One AI author; no human review. Decision-NTRU (for the admitted key law) and
five-sample ring-LWE remain symbolic assumptions; nothing here is a security, constant-time, erasure or deployment claim.
Tags `ibe-n2048-pilot-p1` (`21dc98d`), `-p2` (`6e76d45`), `-p3` (`c714900`) are not moved. **The solver predicate is
P3's, unchanged**: `n2048.py`, `n2048_p2.py`, `n2048_p3.py`, `tree_cert.py`, `centre_cert.py`, `extract_e1.py`,
`extract_bench.py`, `samplerz_c.py` are not edited. Everything new is in new files.

Kinds of statement: **proved** (short argument here; mine, unreviewed), **interval** (upper endpoint of an mpmath interval
computation), **certificate** (output of a per-key certificate program), **finite** (a run; says nothing beyond the inputs
run), **premise** (taken from elsewhere, not re-proved here), **design** (a choice made for the prototype, open to change).

Reproduce (falcon.py at `5145a81`, Python 3.10.12, numpy 2.2.6, mpmath 1.4.1):

    cd extract; export FALCON_PY=...; unset KEYDIR
    Q2048=16760833 KEYDIR2048=dir python3 p4_refusals.py seed; python3 p4_refusals_summary.py     # section 1 (83 seeds)
    SETUP_N=2048 Q2048=16760833 python3 p4_regress.py                                             # section 1
    SETUP_N=1024 python3 p4_setup_test.py fixture | equiv key_101 | sites key_101                 # section 2
    SETUP_N=2048 Q2048=q KEYDIR2048=dir python3 p4_setup_test.py equiv name | sites name          # section 2
    python3 ../fail/rice_2048.py                                                                  # section 3 (45 s)
    SETUP_N=2048 Q2048=16760833 KEYDIR2048=dir python3 c2_test.py 64 first_2026121601             # sections 5, 6

## 1. The 113 solver refusals of the P3 trial

P3's 299-candidate trial at q = 16,760,833 logged 113 proposals that passed the norm test and both invertibility tests and
were then refused by the solver ("gcd"). `p4_refusals.py` replays each of the 83 streams concerned, asserts that every
replayed proposal outcome equals the archived log, and classifies each refusal.

**Proved (A, impossible).** Modulo 2, x^2048 + 1 = (x + 1)^2048, so P = (2, x + 1) is the only prime of the ring above 2
and f ∈ P iff f(1) is even. If f(1) and g(1) are both even, fG − gF ∈ P for all F, G, and q is odd: no solution exists.

**Proved (B, the transformation; proposed by Astra).** For a ∈ {1, −1} put h = f + a g. If hG − gU = q then with
F = U − aG: fG − gF = (h − ag)G − g(U − aG) = hG − gU = q. So a solver success on (h, g) gives a solution for (f, g). One
exact reduction step against the original (f, g) follows; by P2's uniqueness property the reduced (F, G) does not depend on
how the solution was found.

**Finite.** Classes: **101 impossible mod 2, 12 solvable, 0 unresolved** — Astra's split, reproduced. For all 12: the equation
holds in exact integers, the final projection residual is in [−1/2, 1/2), and setup certifies (C0–C3). The gcd of the
absolute norms is 12289 in nine cases (12289 ≡ 1 mod 4096 splits completely), 114689, 147457 and 151019521 in the others;
a = 1 sufficed in eight cases, a = −1 was needed in four. C3 bounds: −23.4846 to −26.1856 (log2).

**Regression case (`p4_regress.py`, rebuilt from the seed, setup v1).** Seed 2026121894, proposal 12: norm and
invertibility pass, solver refuses, gcd 12289, h = f + g is solved, equation and residual exact, **C3 bound 2^−23.484555**
(Astra: −23.484555), i.e. 0.485 bit of room; 8 extractions satisfy the preimage relation exactly. It is the closest to
2^−23 of any mathematically valid basis seen so far. It is **not** a key of the generator.

**What this does and does not change.** The generator still refuses these 12 inputs: the admitted law stays "proposal law
conditioned on norm, invertibility, [P2 solver returns], [setup returns]". Among the proposals of this trial that pass
norm and invertibility and are solvable, 12 of 311 (3.9%) are excluded by the solver predicate. This is a property of
the admitted law that the symbolic Decision-NTRU assumption is stated for; admitting them would be a different law, with a
visibly thinner C3 margin on at least one input, and is not proposed here. Astra's norm-filter counts (42 and 49 of 2,048)
were not rerun.

## 2. Common setup v1 (`extract/setup_v1.py`)

One implementation, selected by `SETUP_N`: 1024 (q = 8,380,417, `extract_bench` as it is) or 2048 (`n2048_p2` loader,
q = `$Q2048`). It loads **copies** of `tree_cert.py` and `centre_cert.py` with nine textual substitutions (listed in
`PATCHES`, each asserted to match exactly once; the sha256 of the files patched is recorded in every output).

- **Explicit positivity checks.** Before each of the six statements of the pinned files that raise when an enclosure is not
  positive (tree_cert.py:97, :117, :128; centre_cert.py:49, :74, :114), and for the root pivots in `centre_cert.certify`,
  v1 evaluates "every lower endpoint > 0" and raises `PositivityRefusal(site)`. **Proved:** a check only refuses and the
  pinned statement after it is unchanged, so v1 certifies only if the pinned programs (with the P3 `cabs_hi`) return the
  same verdicts.
- **P3's `cabs_hi`** (upper endpoint of the squared modulus, then the square root).
- **Typed outcomes.** `SetupRefusal` (not a `ValueError`) has two subclasses, `NotCertified` (a C0–C3 verdict is false)
  and `PositivityRefusal`. Anything else is an arithmetic exception: it is not caught by v1's generator and aborts.
  Classification is by type only; no traceback or source text is read.

**Finite (`p4_setup_test.py`, outputs in `extract/p4_setup/`).**

| Test | Result |
|---|---|
| Astra's N = 1024 fixture f = 2047 + x², g = 2048 + x², F = −2046 − x² − 2x⁴, G = 2047 − 3x² − 2x⁴ | fG − gF = q exact; pinned programs raise `ComplexResult` (a `ValueError`) at centre_cert.py:35; v1 certifies, centre bound 2^−40.874537 (Astra: same); 4 extractions exact |
| N = 1024, keys 101–106: pinned programs vs v1 | same verdicts, every reported number identical (6/6) |
| N = 2048, q = 16,760,833: 5 keys (P2 fresh, P3 trial worst C3, even-power, constructed solvable, regression case) | identical (5/5), against pinned + P3 `cabs_hi` |
| N = 2048, q = 8,380,417: 2 keys (P2 fresh, even-power) | identical (2/2) |
| Six raise sites, one injected fault each, both dimensions | pinned programs raise `AssertionError` / `ZeroDivisionError` / `ComplexResult` at the named line; v1: `PositivityRefusal` at the matching check, all six |
| Unrelated `ValueError` injected into `iv.sqrt` at tree_cert.py:128 | P3 classifier: "refused: positivity" (**Astra's finding, reproduced**); v1: arithmetic exception |
| Unrelated `ValueError` injected elsewhere; sheared key; same key after the patches are removed | arithmetic exception; `NotCertified`; certified |

Faults 2–6 are injected by wrapping functions; no real input reaching those sites is known. f = g = 0 does not reach
them either: the binary64 tree construction divides by zero first (arithmetic exception in both).

**Not done.** `extract_e1.keygen_certified` (row A's generator) is not switched to v1; row A's archived keys were generated
by the pinned code and are unaffected (v1 agrees on all six). Whether the reference should adopt v1 is a decision for Ng.

## 3. Fixed-size record: the 3,904-byte Rice payload (`fail/rice_2048.py`)

Independent check of Astra's bound; its derivation was not available to me.

**Proved.** The Rice code (k = 12) of s2 has 14N + Σ_i ⌊|x_i|/4096⌋ bits before byte padding. A P-byte payload overflows iff
S := Σ_i ⌊|x_i|/4096⌋ > B := 8P − 14N (B = 2,560 for P = 3,904).

**Premise.** Under the forward law of §3.11(c) the N coefficients of s2 are independent D_{Z,σ}, σ = η · 1.17 · √q (6,218.74
at q = 16,760,833). One-identity transfer to the real sampler: P_real ≤ (P_fwd · R)^(512/513), ln R ≤ 1.9514 × 10⁻⁸
(`p3_budget.json`); it needs the same premises as the reliability transfer (certified key, §3.7, §3.10(a), §3.11).

**Interval.** Chernoff with the moment generating function of ⌊|x|/4096⌋ enclosed by mpmath intervals (direct sums over the
first 14 buckets, geometric bounds for the rest, lower bound on the normaliser), then transfer, then a union bound over
131,072 slots. log2 upper endpoints, configurations 1 and 2:

| Payload | Pool payload | Forward, one identity | Any of 131,072 slots, after transfer | Astra |
|---|---|---|---|---|
| 3,856 B | 482 MiB | −153.20 | **−135.90** | < −134 |
| 3,872 B | 484 MiB | −217.39 | **−199.96** | < −198 |
| 3,904 B | 488 MiB | −374.85 | **−357.12** | < −355 |
| 3,968 B | 496 MiB | −794.66 | **−776.11** | < −774 |

All four of Astra's figures are implied by mine (mine are 1.9 to 2.1 bits smaller). *Corrected after the tag (Astra): the
pinned table rounded three entries to nearest (−135.91, −199.97, −776.12; forward −153.21, −794.67); an upper bound must be
rounded up, as it now is. The 3,904 B row was already safe.* A non-rigorous cross-check with the
exact law of S (fixed-point polynomial powering) gives −380.49 for the forward one-identity figure at 3,904 B, so the
Chernoff step loses about 5.6 bits there. At q = 8,380,417 (configuration 3) the same payload gives −1,778. Mean code length before byte
padding: ≤ 3,777.44 B predicted (3,777.4327); payloads measured on 64 keys average 3,777.84 B (max 3,789 B), consistent with about half
a byte of padding *(corrected after the tag: this is not a bound on the padded mean)*.

**Limits.** Conditional on the transfer premises; the union bound treats the pool size as exactly 131,072. The bound is on
the honest pool generator only. Overflow is handled explicitly in the prototype (section 5), not assumed away.

## 4. Configuration 2: what the prototype specifies (`extract/c2_scheme.py`, test encoding "IBBP-P4c2-t1")

**Design; test encodings, not a proposed wire format.** N = 2048, q = 16,760,833, χ = CBD2, du = 24, dv = 4, rep = 1,
256 message coefficients (coefficients 0..255), four slots, pool of S slots.

| Object | Encoding (integers little-endian) | Bytes |
|---|---|---|
| pk | h, 2,048 coefficients in [0, q), 3 bytes each | 6,144 |
| pkh | SHA3-256(LBL "pk" 00 ‖ N u16 ‖ q u32 ‖ du ‖ dv ‖ rep ‖ S u32 ‖ pk) | 32 |
| u | Compress(rh + e₁, 24), 3 bytes per value | 6,144 |
| v_j | Compress(trunc(r·Hid(S_j)) + e₂ⱼ + Encode(m), 4), low nibble first | 128 |
| ciphertext | u ‖ v₁ ‖ v₂ ‖ v₃ ‖ v₄ ‖ tag | 6,688 |

- **Domain separation.** Every hash is SHAKE256 or SHA3-256 of LBL ‖ name ‖ 00 ‖ fixed-length fields, LBL = "IBBP-P4c2-t1/";
  names "pk", "Hs", "Hc", "G" (and "m", "cbd" for test derandomisation). Hid is the archive's existing identity hash
  (label "IB-BP Hid"), disjoint from LBL.
- **Slot selection.** SHAKE256(LBL "Hs" 00 ‖ pkh ‖ u) read as u32 words, masked to bitlen(S − 1) bits; a word ≥ S or equal
  to an earlier slot is skipped (rejection, no modulo bias); the first four kept words are S₁..S₄, ordered and distinct.
- **Binding and tag.** dc = SHA3-256(LBL "Hc" 00 ‖ pkh ‖ u ‖ v₁..v₄); K ‖ tag = SHAKE256(LBL "G" 00 ‖ m ‖ dc), 32 + 32 bytes.
  The tag is compared in constant-time library code (`hmac.compare_digest`); the rest of decryption is not constant time.
- **Parsing.** A string that is not 6,688 bytes long is rejected with no state change. Every 6,688-byte string parses
  (u words ≥ q are accepted by Decompress; no canonicity check) and is rejected, if at all, by the tag.
- **Decapsulation.** Compute S₁..S₄; burn all four records (section 5); with the keys that were alive, in slot order,
  decode m′ and accept the first slot whose tag matches; return K or reject. This is §2's Dec with the order "burn, then
  compute" made explicit.

Differences from `IBE_BURN.md` §2, to be reconciled if this is taken further: pkh covers the parameters and S as well as
h; Hs and Hc take pkh, and G depends on it only through dc *(corrected after the tag: the pinned text said G takes pkh)*;
S need not be a power of two; the four records are burnt **before** the slots are tried, where §2 erases after. As in
§2, Hid takes the slot index only, so two public keys share all identity points.

## 5. Receiver state and functional tests (`extract/c2_store.py`, `extract/c2_test.py`)

**Design.** File of 4,096-byte blocks: two header copies, then one record per slot. A live record holds magic, slot, k,
pkh, payload length, the 3,904-byte payload area, 112 reserved bytes and a SHA3-256 checksum (192 non-payload bytes); a
burnt record is 4,096 zero bytes; anything else counts as not alive. A key whose code exceeds 3,904 bytes raises
`PayloadOverflow` and its slot is left burnt from birth. This conditions each stored key on not overflowing; the change is bounded by the
section 3 figure under the same premises *(the pinned text said the law is unchanged)*.

State transitions of `burn_and_take(slots)`, the only way key material leaves the store:

| Step | Action |
|---|---|
| 0 | exclusive lock (flock); re-read header |
| 1 | recover: if the header carries an intent, zero those slots, sync, clear, sync |
| 2 | read the four records into memory |
| 3 | write header (epoch + 1, intent = the four slots) to the other header copy; **sync** |
| 4 | overwrite the four records with zeros; **sync** |
| 5 | write header (intent cleared); **sync**; advance the anchor |
| 6 | return the keys (None where not alive); unlock |

`decapsulate` computes K only from step 6's return value. **Proved (about the program, given that `fsync` makes writes
durable and block writes are atomic):** no K is released before step 4's sync returned; a crash before the intent
header reaches the medium leaves the state unchanged (the write can land before step 3's sync returns, and recovery then
burns: *corrected after the tag*); once it is on the medium the burn is completed by recovery, so the four records are never left partly burnt
after recovery. The anchor is an optional monotonic counter kept outside the store; opening a store whose epoch is below
the anchor raises `RollbackDetected`.

**Finite (one master key from the P3 trial, seed 2026121601, C3 2^−26.145; test pool S = 64, all 64 identity keys
extracted with E-1/C-1; `c2_test_S64.json`).**

| Test | Result |
|---|---|
| Round trip, 4 ciphertexts | K recovered 4/4; four records zero afterwards; same ciphertext again rejected |
| All 16 live/spent patterns × 4 ciphertexts (64 cases) | K iff at least one slot alive; the matching slot is the first alive one; replay rejected; 64/64 |
| Stream of 192 messages on one store | 28 recovered (7 / 3 / 9 / 9 with 4 / 3 / 2 / 1 live slots), 164 rejected with all four spent; every outcome as predicted from the live set |
| Wrong length (0, 100, 6,687, 6,689 bytes) | rejected, store image unchanged, no sync, original still decrypts |
| Tag bit flipped; a bit of each v_j flipped | rejected; the **same** four records are burnt; the original is then rejected |
| A bit of u flipped | rejected; four **other** slots burnt (0 in common here); the original still decrypts |
| All-zero, all-0xFF, random 6,688 bytes | rejected; their four slots burnt; other slots untouched |
| One bit of a stored record flipped | record counted as not alive; K recovered through the next slot; record zeroed |
| Ciphertext for another pkh; store opened with another pkh | rejected; `WrongKey` |
| Overflow: synthetic 4,608-byte key; key of exactly 3,904 bytes | `PayloadOverflow`, slot left burnt; accepted and read back |
| Crash at each of 12 points × 4 loss modes of unsynced writes (simulated disk, 48 cases) | K released in 0 crashed runs; after recovery the four records are all zero (43) or all alive (5, only when the crash preceded the intent sync); burnt ⇒ replay rejected, unchanged ⇒ ciphertext still decrypts |
| At release | the durable image already has the four records zero and nothing unsynced; 3 syncs per decapsulation |
| Process killed at each of the 12 points, real file | same invariants, 12/12 |
| 8 processes, and 8 threads, on the same ciphertext | exactly one releases K, seven reject |
| 2 processes, two ciphertexts sharing one slot, 6 rounds | both keys recovered 6/6 |
| Rollback: store restored, anchor kept | `RollbackDetected` |
| Rollback: store **and** anchor restored, or no anchor | **the original ciphertext decrypts again** |

Timings here (Python, one core, this VM): encapsulation 35 ms, decapsulation 15 ms, burn on ext4 with fsync 9.6 ms median.

**What these tests are.** Functional evidence that the specified state machine behaves as specified on one test pool under
simulated deletion. They are not evidence about the failure tail (a few hundred decryptions), CCA security, or erasure.
Astra's comparison with reusable-key ML-KEM-768 was not rerun (OpenSSL 3.0.2 here has no ML-KEM); the property compared
(a reusable key decrypts the same ciphertext again) is not in question.

**Consequences of the specification, visible in the tests.**
- Any 6,688-byte string burns four slots. S/4 strings spend the whole pool if their four-slot sets are
  disjoint (corrected after the tag, Astra: arbitrary strings overlap; 32,768 uniform four-subsets spend 63.21% of 131,072
  slots in expectation); altering v or the tag of an intercepted
  ciphertext spends exactly its slots. This is §2's rule "erase all four whether or not any matched", needed by the outer
  theorem; availability against an active sender is not a property of the scheme.
- A crash between steps 3 and 6 loses the message: the slots are burnt and K was never released (at most once, not exactly once).

## 6. Durable burning before release: what was investigated

The prototype orders the operations correctly; that is all it establishes. Whether the old payload is *gone* depends on the
storage stack, which this work did not and cannot test from inside a VM.

| Question | Finding |
|---|---|
| Is K withheld until the burn is synced? | Yes, by construction and in 60 crash cases (section 5). |
| Does `fsync` + in-place overwrite remove the old bytes from the medium? | **Not established.** Flash translation layers remap writes; copy-on-write and snapshotting filesystems, data-mode journals, backups, swap and hibernation images can retain the old block. On this VM's ext4 the overwrite is in place at the filesystem level; nothing is known below it. |
| Is the in-memory copy erased? | No. Python objects are not wiped; a real implementation needs locked, wiped buffers. |
| Is rollback prevented? | Only detected, and only with a counter the adversary cannot roll back with the file (section 5). Without one, restoring an old image restores the keys. |
| Cost of the ordering | 3 syncs and 6 block writes per decapsulation *(the pinned text said 5)*; 9.6 ms median here. |

**Direction I would test next (not implemented).** Keep the 488 MiB of records encrypted under per-record keys arranged in
a key tree whose root lives in a small erasable store (TPM NV, secure element, or a battery-backed register); a burn then
re-keys one root-to-leaf path and replaces the root. Erasure of four records reduces to the erasure and rollback
protection of one 32-byte value, which is the kind of object hardware can actually forget. This is the standard
construction for secure deletion on media that cannot overwrite in place; it adds about 17 hash/AEAD operations per slot.

## 7. Not done / limits

- Hardness: both assumptions symbolic. No parameter adopted. No claim of CCA security for the prototype's concrete hashes.
- §3.7's floating-point lemmas, §3.11 line by line and the Gaussian comparison lemma remain unread by anyone but AI readers.
- The second 299-candidate trial is deferred, as instructed. The 0.997% limit still covers q = 16,760,833 only.
- v1's positivity branches are exercised by injected faults only.
- Sections 4–6 are one design by one author; no reader has seen them at the time of the tag.
- The test pool has 64 slots; nothing was run at 131,072 slots.

## 8. Fresh-reader check of the pinned version (2026-12-14)

An AI reader (not a human cryptographer) reviewed tag `ibe-n2048-pilot-p4` under `REVIEW_BRIEF_N2048_P4.md`; its report and
frozen Part 1 notes are `REVIEW_N2048_P4_fresh_reader.md` and `REVIEW_N2048_P4_fresh_reader_part1_notes.md`. I checked each
finding against the code and outputs. All corrections are after the tag; the tag is not moved.

**Errors, all confirmed.**

| | Finding | Check and correction |
|---|---|---|
| E1 | `flock` does not exclude two threads sharing one `Store`, nor a parent and a forked child: both callers got the four live keys | Reproduced (`extract/c2_lock_test.py`, pinned code: 4 and 4 in both cases; control with one handle each: 4 and 0). **Fixed in `c2_store.py`**: a mutex per handle, and a handle inherited through fork is reopened. After the fix: 4 and 0 in all three cases. The pinned §5 row "8 threads" ran on the simulator's mutex with one store per thread and did not exercise this. Each caller still synced the zeros before returning, so no K preceded a synced burn; the defect was that key material left the store twice. |
| E2 | "G takes pkh" | Wrong; G takes m and dc. Text corrected (section 4). |
| E3 | "5 block writes" | 6. Corrected (section 6). |
| E4 | "mean payload ≤ 3,777.43 B" | It is the unpadded mean. Corrected (section 3). The overflow bound is unaffected. |
| E5 | `open()` checked the anchor before taking the lock: a false `RollbackDetected` on an honest store | Confirmed by reading. **Fixed**: header read, anchor check, recovery and anchor advance are all under the lock. |
| E6 | "a crash before step 3's sync leaves the state unchanged" | Too strong; the archived rows already show "intent written / keep" ending burnt. Corrected (section 5 and the file header). |

**Gaps.**
- **G1 (setup v1):** tree_cert.py:128 also divides by the square root of the *binary64* leaf; v1 guards only the interval
  statement, so a non-positive binary64 leaf would be an arithmetic exception (abort), not a refusal. Left as it is and
  now stated: no input reaching it is known, and whether it should be a refusal is a design decision for the next revision.
- **G3:** header and record checksums are unkeyed. Rollback detection covers verbatim restores only; an adversary who can
  edit the file can forge any epoch. Now stated in the file header.
- **G4:** `FileAnchor` is not atomic and a missing file reads as 0 (fails open). It is a stand-in; now stated. The anchor
  advance in `open()` is now under the store lock.
- **G5:** `put()` worked on an opened store and could revive a burnt slot. **Fixed**: it raises on an opened store.
- **G6:** a fresh store had one valid header copy. **Fixed**: both copies are written at creation; a flipped bit in copy 0
  of a fresh store now opens with all slots live (`c2_lock_test_fixed.json`).
- **G7, G10:** the conditioning by overflow, and two further differences from §2 (burn-before-try; Hid without pk).
  Corrected in sections 5 and 4.
- **G2, G8, G9:** already stated limits (injected faults only; transfer premises; the test pool is re-extracted per
  machine and cached, so payload statistics are not bit-reproducible).

After the fixes `c2_test.py 64` was rerun on the same pool: every boolean, count and slot list is identical to the pinned
output (timings differ); `c2_test_S64.json` is the rerun. `c2_lock_test_pinned.json` / `_fixed.json` hold the E1, G5, G6
cases before and after.

**Confirmed by the reader's own derivation or rerun:** the 101 / 12 / 0 split (own replay of all 299 streams, written
before reading this report), "12 of 311", the unchanged solver predicate, the nine substitutions and typed classification
of v1, the raise-site list, the Rice method and figures (its own bound: −135.91, −200.01, −357.15, −776.15), encodings,
domain separation, slot selection, K only after the burn, every row of the §5 table, a second master key at pool size 40,
and 96 crash cases of its own inside recovery. It notes 151019521 = 12289².

**Not checked by the reader:** the transfer premises (§3.7, §3.10, §3.11, `p3_budget.json`), whether C0–C3 imply what the
certificate is used for, P2's uniqueness property beyond one case, every Astra figure, q = 8,380,417 at N = 2048, any run at
131,072 slots, real power loss or storage below the filesystem, hardness, CCA, constant time.
