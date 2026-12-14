# Fresh-reader review: IB-BP N = 2048 pilot P4

**I am an AI reader, not a human cryptographer.** Nothing below is a security claim, an endorsement of a parameter set, or a substitute for human review.

- Reviewed: `ngzhengyu9797/pqc-research-archive`, tag `ibe-n2048-pilot-p4` (`11d04cd`), directory `puncture/burn/ibe`; brief `REVIEW_BRIEF_N2048_P4.md` at `db5825c`.
- falcon.py at `5145a81`. Python 3.10.12, numpy 2.2.6, mpmath 1.4.1 (mpmath 1.3.0 for one semantics check). No Sage.
- The repository was not edited, committed to or tagged. Reruns were done in an exported copy of the tag; fresh outputs were compared with the archived ones.
- Order followed: Part 1 was written and frozen (`PART1_NOTES_frozen.md`, sha256 `612713cb…02f8`) before `PILOT4_N2048.md`, `IBE_BURN.md` §4i, `p4_*`, `setup_v1`, `c2_*`, `rice_2048` were opened.
- One sentence of the frozen notes is stale (line 131: a rerun "in progress at freeze time"). That rerun finished after the freeze; its result is under C8. The frozen file is unchanged.

File references are `file:line` at the tag. `PILOT4` = `PILOT4_N2048.md`; code paths are relative to `puncture/burn/ibe/`. "Own" = my code in `part1/` or `part2/` of my workspace, outside the repository.

## Summary

| Section | Verdict |
|---|---|
| §1 solver refusals | Confirmed: 101 / 12 / 0, all exact checks, "12 of 311". No error found. |
| §2 setup v1 | Confirmed on what was rerun. Two small gaps (G1, G2). |
| §3 Rice bound | Confirmed numerically and against my own bound. One loose statement (E4), premises not checked. |
| §4 scheme spec | One wrong sentence (E2). Encodings and slot selection confirmed. |
| §5–§6 store | Ordering confirmed. Three errors (E1, E3, E5) and five gaps (G3–G7). The largest is E1: the lock does not exclude two users of one file handle. |

## 1. Errors

**E1. The exclusive lock does not hold between threads sharing one `Store`, or between a parent and a forked child.**
`extract/c2_store.py:45-48` uses `flock` on the file descriptor. `flock` belongs to the open file description, so a second `LOCK_EX` on the same descriptor succeeds at once.
Own test (`part2/adv_store.py`, case A, real file): two threads on one `Store` each received 4 live keys from `burn_and_take` for the same four slots; so did a parent and a forked child. The control (one descriptor each) gave 4 and 0.
Each caller still syncs zeros before returning, so "no K before the burn is synced" holds, but the same key material is handed out twice.
Affected statements: `PILOT4:159` (step 0 "exclusive lock"), `PILOT4:155` ("the only way key material leaves the store"), `PILOT4:191` ("8 processes, and 8 threads … exactly one releases K"), `c2_store.py:15`.
The thread row of the table was run on `SimDisk`, whose lock is a mutex (`c2_test.py:154-157`, `c2_store.py:71`), with one `Store` per thread; it does not exercise `flock`.

**E2. "Hs, Hc and G all take pkh" is not what the code does.**
`PILOT4:145-146`. `kdf` is `SHAKE256(LBL "G" 00 ‖ m ‖ dc)` (`extract/c2_scheme.py:69-70`, also `c2_scheme.py:20` and `PILOT4:137`). G depends on pkh only through dc.

**E3. "5 block writes per decapsulation" should be 6.**
`PILOT4:220`. One intent header, four records, one clearing header (`c2_store.py:176-178`). Own count: 6 writes, 3 syncs (case K).

**E4. "Mean payload: ≤ 3,777.43 B predicted" is not an upper bound on the mean payload in bytes.**
`PILOT4:113-114`. 3,777.43 is (14N + N·E[φ])/8, the mean bit length divided by 8 (`fail/rice_2048.json`, "mean payload bytes (upper)"). Byte padding adds about half a byte. The archived measurement (3,777.84) and my fresh pool (3,778.34) both exceed it. The overflow bound itself is not affected.

**E5. `open()` reads the header and checks the anchor before taking the lock.**
`c2_store.py:149-152` precede `dev.lock()` at `:153`. Own test (case D): another handle completes a correct burn between the header read and the anchor read; `open()` raises `RollbackDetected (store epoch 0 < anchor 1)` on an honest store. It fails closed, but it is a false alarm. The anchor advance at `:156` is also outside the lock (see G4).

**E6. "A crash before 3's sync leaves the state unchanged" is too strong.**
`c2_store.py:23`, `PILOT4:168-169`. The intent write can reach the medium before the sync returns; recovery then burns. The archived rows show it: "intent written / keep" ends burnt, and only 5 of 48 cases end unchanged (`extract/c2_test_S64.json`, test 6). `PILOT4:188` words it correctly. No safety effect; one more lost message.

## 2. Gaps

**G1. A non-positive binary64 leaf at `tree_cert.py:128` is an abort in v1, not a refusal.**
Line 128 holds two statements. v1 guards the interval one (`extract/setup_v1.py:50-51`); `eb.SIGMA / math.sqrt(a)` on the binary64 leaf is unguarded and would raise `ValueError` or `ZeroDivisionError`, which `setup_v1.py:102` files as "arithmetic exception" and `keygen_certified` does not catch (`setup_v1.py:19-20`). Whether that is a statement about the key is a design decision the report does not discuss (`PILOT4:61-69`). No input reaching it is known to me.

**G2. v1's positivity branches are tested by injected faults only.**
Stated at `PILOT4:83` and `PILOT4:233`. I agree and found no natural input either. A lower endpoint of +inf passes `positive()` (`setup_v1.py:40-43`); I did not find a path that produces one.

**G3. The header checksum is unkeyed, so rollback detection covers verbatim restores only.**
`c2_store.py:88`, `:131-133`, `:152`. Anyone who can write the file can restore old records and write a header with any epoch. `PILOT4:219` and `c2_store.py:27` speak of an anchor "the adversary cannot roll back", not of an adversary who edits. From reading; no test.

**G4. `FileAnchor` is not atomic and fails open.**
`c2_store.py:81-86`. Own test (case E): `advance(6)` interleaved with another `advance(9)` leaves 6; a truncated or deleted anchor file reads 0, which disables detection. `open()` calls `advance` outside the store lock (`c2_store.py:156`), so the interleaving is reachable after a crash that left the anchor one behind. It is described as a stand-in (`c2_store.py:79`); the limits are not listed in `PILOT4` §5–§6.

**G5. `put()` works on an opened store.**
`c2_store.py:144`: no lock, no sync, no check. Own test (case G): a burnt slot was made alive again. "Burnt stays burnt" is a caller convention, not something the store enforces.

**G6. A fresh store has one valid header copy.**
`c2_store.py:143` writes zeros to copy 1. One flipped bit in copy 0 gives `HeaderCorrupt` (case C2). The two-copy scheme protects only after the first burn.

**G7. "Leaves the law of the stored keys unchanged" is not literally true.**
`PILOT4:152-153`. Dropping overflowing keys conditions each stored key on not overflowing. The change is bounded by the §3 figure, so it is negligible under the same premises, but it is a conditioning, and the set of slots burnt from birth becomes part of the state.

**G8. The Rice bound rests on premises I did not verify.**
`PILOT4:96-98`, `fail/rice_2048.py:9-16`. Taken as given: independence of the s2 coefficients under the forward law (§3.11(c)), the one-identity transfer with ln R ≤ 1.9514 × 10⁻⁸ (`extract/p3_budget.json:12`), and its direction. The report marks these as premises. Also `ETA` enters as a 16-digit decimal string (`rice_2048.py:22`); if the defined η is not exactly that decimal, σ is enclosed only to about 10⁻¹⁶ relative. The effect on the figures is far below the digits quoted.

**G9. The c2 test is not bit-reproducible.**
Extraction is randomised, so the pool differs per run (`extract/c2_test.py:26-29`). My fresh `c2_test.py 64 first_2026121601` matched the archive in every boolean, count and slot list; it differed in timings and payload statistics (mean 3,778.34, max 3,791 against 3,777.84, 3,789). The test also caches the pool in a pickle (`c2_test.py:29`), consistent with "simulated deletion" (`PILOT4:198`).

**G10. Differences from `IBE_BURN.md` §2 not in the list at `PILOT4:145-146`.**
§2 erases after trying the slots (`IBE_BURN.md:79-80`); the prototype burns first (stated at `PILOT4:141-143`, not in the list). Hid takes the slot index only, with no pk, N or q (`c2_scheme.py:21`, `extract/extract_bench.py:98`), as in §2; two public keys share all identity points. At N = 2048 the Hid mask is 24 bits by textual substitution (`extract/n2048.py:34`).

## 3. Confirmed

**C1. Proof (A), prime above 2.** `PILOT4:30-31`, `extract/p4_refusals.py:5-6`. Same argument as my frozen Part 1 answer.

**C2. Proof (B), transformation.** `PILOT4:33-36`, `p4_refusals.py:7-9`, `:43`. The identity is correct. My Part 1 used g′ = g + t f; both are unimodular changes of the pair. The uniqueness of the reduced (F, G) is a P2 premise; in one gcd-1 case my transformed solution equalled the direct one after reduction.

**C3. 101 impossible, 12 solvable, 0 unresolved.** `PILOT4:38`, `extract/p4_refusals_summary.json`. My own replay of all 299 streams (written before reading P4) gave the same split, and norm gcd 1 for all 299 accepted proposals.

**C4. Details of the twelve.** `PILOT4:39-41`. gcd 12289 in nine cases, then 114689, 147457, 151019521; a = 1 in eight, a = −1 in four; C3 from −23.4846 to −26.1856. All match the archive. Remark: 151019521 = 12289².

**C5. Reruns of §1.** `p4_refusals.py` for seeds 2026121601, …668, …731, …858, …894: identical to the archive apart from timing fields. `p4_refusals_summary.py`: byte-identical JSON. `p4_regress.py`: identical apart from `setup_s`; C3 2^−23.484555 (`PILOT4:43-46`).

**C6. "12 of 311".** `PILOT4:49-51`. 12 solvable refusals + 299 solver successes. It is a count on this trial, as the report says.

**C7. Solver predicate unchanged.** `PILOT4:6-8`. `git diff b1aff79 ibe-n2048-pilot-p4 --stat` shows new files only; none of the eight listed files changed.

**C8. P3's classifier misfiles an unrelated `ValueError`.** `extract/n2048_p3.py:40-54`, `PILOT4:80`. Own Part 1 case: a `ValueError` raised inside `mp.log` while `tree_cert.py:117` runs is filed "refused: positivity". Fresh `sites` run at N = 2048: fault 7 is positivity under P3 and arithmetic under v1.

**C9. v1 classification is by type only.** `setup_v1.py:97-102`, `PILOT4:67-69`. No traceback or source text is read.

**C10. v1 substitutions.** `setup_v1.py:45-64`: nine, each asserted to match once (`:70`). Two replace an assertion by `positive()`, six insert a check or change an import, one is P3's `cabs_hi`. `positive()` refuses on a NaN endpoint (`:43`). The new `cabs_hi` is still an upper bound of |x| (`:54-55`). The "only refuses" argument (`PILOT4:63-65`) holds by reading.

**C11. Raise sites.** v1's six sites plus the root pivots (`setup_v1.py:10-12`) equal my Part 1 list, which also had `centre_cert.py:35` (handled by the `cabs_hi` substitution). I found no other interval square root, logarithm or division in `tree_cert.py` and `centre_cert.py` that can raise on a non-positive enclosure after those checks.

**C12. Reruns of §2.** `fixture` (N = 1024), `equiv key_101` and `sites key_101` (N = 1024), `equiv refused_2026121894_12` and `sites first_2026121601` (N = 2048): all identical to the archived JSON. Rows of `PILOT4:73-81` match the archive; 6 + 5 + 2 = 13 keys (`IBE_BURN.md:1869`).

**C13. Rice bit count and threshold.** `PILOT4:93-94`, `rice_2048.py:5-7`. Same formula as my Part 1.

**C14. Rice bound, method.** `rice_2048.py:24-39`: bucket sums are exact enclosures; the tail uses φ(k) ≤ k/M and a ratio asserted below 1; the normaliser is a lower bound; any λ > 0 is valid; the event is S ≥ B + 1; transfer then union as stated. No flaw found.

**C15. Rice bound, figures.** Fresh run: JSON identical to the archive. Against my Part 1 bound (log2, forward / any of 131,072 slots):

| Payload | P4 (`PILOT4:106-109`) | Mine |
|---|---|---|
| 3,856 B | −153.21 / −135.91 | −153.21 / −135.91 |
| 3,872 B | −217.39 / −199.97 | −217.43 / −200.01 |
| 3,904 B | −374.85 / −357.12 | −374.88 / −357.15 |
| 3,968 B | −794.67 / −776.12 | −794.70 / −776.15 |

Mine are slightly smaller (continuous λ); P4's are implied by mine.

**C16. Encodings.** `c2_scheme.py:36-46`. pack/unpack round trips; Compress(·, 24) is injective on [0, q) and Decompress inverts it for every y; 16,383 of the 2²⁴ words are not in its image and are still accepted, as stated (`PILOT4:139-140`). Decode is 1 exactly on [4190209, 12570624].

**C17. Domain separation.** `c2_scheme.py:34-35`. Names contain no zero byte, so `name ‖ 00` is prefix-free; all fields after it are fixed length (coins excepted, test only, `c2_scheme.py:71-73`).

**C18. Slot selection.** `c2_scheme.py:57-67`. Own reimplementation from the written rule agrees on 900 inputs; four distinct in-range slots for S = 8, 40, 64, 100, 131072; chi-square on 20,000 samples unremarkable. Rejection after masking is unbiased.

**C19. K only after the burn.** `c2_store.py:190-191`, `:176-181`. `trial` runs on the return value of `burn_and_take`, which returns after the zero sync, the clear sync and the anchor advance. The tag comparison is `hmac.compare_digest` (`c2_scheme.py:94`).

**C20. §5 table against `c2_test_S64.json`.** Every row of `PILOT4:178-194` matches the archive: 4/4; 64/64; 192 messages, 28 recovered (7/3/9/9), 164 rejected; 48 crash cases, 43 burnt and 5 unchanged, 0 releases; 12/12 process kills; 1 of 8; 6/6; three rollback rows. 48 + 12 = 60 (`PILOT4:216`). Timings 35 ms, 15 ms, 9.6 ms match.

**C21. Second master key and pool size.** Own key from `p3_setup.py first 2026121602` (certified, C3 2^−26.21), `c2_test.py 40`: every boolean as in the S = 64 run; stream 120 messages, 18 recovered.

**C22. Own crash and corruption cases** (`part2/adv_store.py`). Crash at each device operation of recovery, 96 cases: always burnt, other slots untouched. Torn 4,096-byte writes (512, 2,048, 4,095 bytes kept) of the intent header, the clearing header and a record: unchanged or burnt, never mixed. Injected fsync error at the zero sync: no keys returned, lock released, next call recovers. 222 single-bit record corruptions: none accepted as alive. Truncated file: missing slots read as burnt.

**C23. Limits stated in the report hold.** `PILOT4:211-220`, `c2_store.py:25-28`, `IBE_BURN.md:1872-1876`: physical erasure, in-memory erasure and rollback without a trusted counter are not established, and the text says so.

## 4. Not checked

- Any hardness, CCA, constant-time, erasure or deployment property. None is claimed (`PILOT4:3-5`, `:230`).
- `IBE_BURN.md` §3.2, §3.7, §3.10, §3.11 and `p3_budget.json`: the forward law, the Rényi bound and the floating-point lemmas were used as premises (`PILOT4:96-98`, `:231`).
- The inner logic of `tree_cert.py`, `centre_cert.py`, `extract_e1.py`: I checked raise sites and substitutions, not whether C0–C3 imply what the certificate is used for.
- P2's uniqueness property of the reduced basis (`PILOT4:35-36`), beyond one case.
- All "Astra" figures and attributions (`PILOT4:38`, `:45`, `:52-53`, `:75`, `:80`, `:104-111`, `:200`): no source for them was available to me.
- `p4_refusals.py` for the other 78 seeds; my own replay covers their classification, not their setup certificates.
- `p4_setup_test.py equiv` for 10 of the 13 keys, and everything at q = 8,380,417 for N = 2048 (`PILOT4:76-78`).
- The claim that f = g = 0 does not reach the positivity sites (`PILOT4:83-84`).
- The non-rigorous exact-law cross-check in `rice_2048.py` (`PILOT4:111-113`) and the configuration 3 figure −1,778.
- Any run at 131,072 slots (`PILOT4:235`); pool sizes tested: 64 and 40 (16 for synthetic store cases).
- Power loss on real hardware, filesystems other than this VM's ext4, `fsync` semantics below the filesystem, torn writes on a real device.
- The failure tail of decryption (a few hundred decryptions were run).
- The key-tree direction in `PILOT4:222-226`: not implemented, not reviewed.
- `samplerz_c.py` and the sampler's actual output law.
- mpmath's interval arithmetic was trusted; no second interval library or Sage was used.
