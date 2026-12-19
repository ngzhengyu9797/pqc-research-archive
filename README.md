# pqc-research-archive

Public archive of shelved prototypes and design studies from a search for a key-encapsulation mechanism (KEM) better than ML-KEM-768 (Kyber).
Nothing here has had human cryptographic review, and nothing here is safe to deploy. It is kept as research history.

Two lines of work continued in their own repositories:

- [tls-ticket-provenance-study](https://github.com/ngzhengyu9797/tls-ticket-provenance-study): the TLS resumption-ticket case study, completed.
- [shifted-norms](https://github.com/ngzhengyu9797/shifted-norms): the arithmetic of the NTRU equation that came out of the N = 2048 setup trials in `puncture/burn/ibe/`, as research drafts open for review.

Baseline for every comparison (same machine, AVX2 build): ML-KEM-768 encapsulation about 35,000 cycles, core-SVP 183 bits classical,
failure probability 2^-165, public key 1,184 B, ciphertext 1,088 B.

## Prototypes

| Prototype | Goal | Strongest evidence | Known limitations | Why shelved |
|---|---|---|---|---|
| Five Kyber-family candidates (notes only, no code) | Add hidden noise or structure to Kyber for more security at the same speed | Estimator runs: doubling noise variance buys 18 bits; 12 hidden transform dimensions move the failure rate from 2^-165 to 2^-75 | Hand estimates, no implementation, no independent review | Best gain under 10 bits; every receiver-removable noise costs decryption margin at about the rate it buys security; a sixth idea was published first as Cobalt |
| Dual KEM, `dualkem/dualkem.c` | Shared key stays secret unless both ML-KEM and Classic McEliece are broken | 3,000 of 3,000 round trips agree and 3,000 of 3,000 tampered ciphertexts rejected; encapsulation 98,494 cycles (2.83x) at category 1 and 147,924 (4.21x) at category 3 | No security proof, no constant-time audit, no known-answer tests; public key 262 KB to 525 KB, too large for a TLS key share | Misses "close to Kyber" speed; the combiner is a known design; BSI advised against Classic McEliece for new developments on 1 October 2026 |
| Signed policy updates, `selfimprove/` | Change cipher parameters safely: estimator flags a review, a human approves, clients reject rollback and forgery | Demo: unapproved proposal, replayed older version, wrong-key signature and edited manifest all rejected; client reports the suite it used (`selfimprove/demo_output.txt`) | Attack is a hand-edited model; one approver; signing key is a plain file; client state unprotected; both ends in one process; protects future traffic only | Signed updates, rollback protection and suite manifests already exist (TUF, RFC 5698, crypto-agility manifest draft); any approved list can be shipped through them |
| Amortized hedge, `dualkem/hedge_bench.c` | Pay for the second cipher once, then run at Kyber speed | 20,000 of 20,000 keys agree; 35,806 cycles per message against 34,736 for plain ML-KEM-768 (1.03x); ciphertext unchanged at 1,088 B | No proof; needs state on both sides; breaks on lost or reordered messages without resynchronisation; device theft falls back to Kyber alone | It is the known "mix in a pre-shared key and ratchet" pattern (RFC 8784, RFC 9973, Rosenpass, Signal) |
| Pre-release policy checker (idea only, no code) | Catch unsafe policy changes before release, including mixed-version fleets | Reasoning only: any list the checker approves can be expressed in a signed allowlist, so runtime guarantees are equal | Not built; cannot force an out-of-date machine | Useful as an operator-error check, not as research; close prior work exists (ePrint 2026/819) |
| Ticket-study first run, `ticket-study-origin/` | Test whether safe TLS tickets can be kept after a policy change | First 1,000-connection matrix and the Go two-ticket check | Superseded: the first-run result files predate the fail-closed history rule and the independent cross-check; the harness source here is the later, corrected version | Completed and moved to the study repository linked above |

## Feasibility laps after the archive (reports only; no new KEM was built)

| Lap | Question | Result | Page |
|---|---|---|---|
| Recovery after state exposure | Can periodic HQC-3 refreshes restore protection cheaply? | Closed: the one gap found is covered by one-way ratcheted key exchange (ePrint 2018/296) | `recovery/FEASIBILITY.md` |
| HQC-style primitive | Does HQC's security need its most expensive operation? | Closed: HQC-3 measured 9.5x / 18x ML-KEM-768 (encaps / decaps); routes examined are published or engineering | `primitive/hqc_profile.c`, `LAB_NOTES.md` |
| Smaller-ring Module-LWE | Does a degree-128 ring give a security advantage near ML-KEM speed? | Closed: no measurable separation; published design space (Rudraksh, Espada) | `primitive/SMALL_RING.md` |
| NTRU Prime | Can a non-cyclotomic ring be fast at all three operations? | Closed: sntrup857 38x / 2.7x / 2.3x, ntrulpr857 2.7x / 3.1x / 3.1x (LPRime figures provisional, no known-answer tests) | `ntruprime/NTRU_PRIME.md` |
| Open questions | Which KEM questions do researchers state as open? | Two with solid evidence, one thin; the correctness gap was later closed by ePrint 2026/3104 | `openq/OPEN_QUESTIONS.md` |
| Validity rule without re-encryption | Is there a new exact ciphertext-validity check? | Closed for this candidate: the provable rule is NTRU's/POLKA's; the distance rule is not shown equivalent | `openq/VALIDITY_RULE.md` |
| Masking-friendly design | Can a new design afford a higher masking order? | Closed: Scabbard's advantage explained; the sampler idea is rejected for lack of a security argument; Topaz decoder parked as an open lead | `openq/MASKING.md` |
| Exact-u variant of ML-KEM-768 | Do 192 extra ciphertext bytes remove a protected operation in decapsulation? | Closed at the paper stage: only a cheaper u-comparison, which Coron et al. (ePrint 2021/1615) already largely achieve without a wire-format change | `openq/EXACT_U.md` |
| Recover the randomness instead of regenerating it | Can a construction cut both randomness regeneration and the consistency check under masking? | Closed: it returns to published NTRU; the cubic-identity check is unproved and cannot buy a masking order alone (free check leaves 2,534k vs 1,758k cycles at order 2 in ePrint 2022/1188) | `openq/RECOVERED_RANDOMNESS.md` |
| Toy grid: geometry of protected decoding | On a 17 x 17 grid with 2 bits and noise of -1/0/+1, does joint decoding save secret multiplications? | Archived: packed one-axis decoder uses 5 against 6 (verified); it spends noise margin and uses one coordinate; lower bounds are conditional; two-coordinate layouts not searched | `geom/TOY_GRID.md` |
| Topaz decoder budget | Could a cheaper decoder buy one higher masking order in Topaz at the same total cost? | Closed on paper: no Topaz implementation or timings exist, so the budget is undetermined; a labelled proxy gives a positive budget; sender proof and 33.4 KB ciphertext remain | `openq/TOPAZ_BUDGET.md` |
| NTRU+ encoding change | Can one encoding change remove a protected step from NTRU+ decapsulation (Algorithm 13)? | Closed on paper: freeing the sender's randomness removes the masked sampler but swaps in a different protected check and drops the consistency check the published KEM proof depends on; net saving unresolved | `ntruplus/NTRUPLUS_ENCODING.md` |
| Two-device decapsulation | Can a change remove sequential device exchanges from threshold ML-KEM-768 decapsulation while keeping chosen-ciphertext security and one encapsulation? | Closed on paper: letting the endpoint run the validity check locally cuts 217 rounds to one round trip but is already published (Ladon) and needs a trusted endpoint | `threshold/TWO_DEVICE.md` |
| Fallback-key prehash | Does hashing the ciphertext locally before the shared fallback hash cut threshold ML-KEM-768 decapsulation to 72 rounds with a security bound? | Paper result: 217 to 72 rounds (estimate); no verbatim theorem, short lemma missing, collision term 648 q^3 / 2^512; decapsulator leaves FIPS 203; performance observation only | `threshold/FALLBACK_PREHASH.md` |
| Offline first message | Can a first message to an offline recipient stay confidential after later state copy at about one ML-KEM-768 encapsulation? | Paper comparison: plain pool needs 1.27 TB of public keys; lattice Bloom filter KEM needs 19 to 47 GB of secret key; one candidate (redundant picks from a shared-matrix pool) prototype measured: sender 0.74x to 0.92x of standard ML-KEM-768 with cached matrix, 1.15x without; security argument unreviewed | `puncture/FOUR_SLOT_BENCH.md`, `puncture/FOUR_SLOT_PROOF.md`, `puncture/OFFLINE_FIRST_MESSAGE.md`, `puncture/proto/` |
| Burn-on-attempt pool | Can the four-slot pool drop re-encryption and the decoding-failure term by erasing its slots on every decapsulation attempt? | Classical random-oracle proof with constant loss 16 and no failure term; one independent AI review found no failing step (corollary-level combination of known transforms); prototype receiver 0.49x of ML-KEM-768 decapsulation, 0.90x worst case; one-packet kill and state-rollback hazards; no human review | `puncture/burn/BURN_POOL.md`, `puncture/burn/BURN_POOL_REVIEW.md`, `puncture/burn/proto/`; identity-based design study in `puncture/burn/ibe/` (goal and ML-KEM baseline in its section 0; conditional theorem; two AI fresh-reader reports on the sampler bound; key extraction prototyped, Enc/Dec not implemented; no human review) |

Threshold for resuming: one proposed change to how a sender encapsulates or a receiver decapsulates, the security property it buys,
and a cost calculation showing the gain survives across the whole KEM.

These laps additionally used libntruprime-20260717, libcpucycles-20260901 and librandombytes-20240318 (not included), and the
papers cited in each page (not included).

Figures are from one cloud VM (Intel Xeon Platinum 8259CL, gcc 11.4.0); see `LAB_NOTES.md` for the full record, including corrections made along the way.

## Contents

- `LAB_NOTES.md`: the running notes, including later corrections.
- `primitive/`, `recovery/`, `ntruprime/`, `openq/`, `geom/`: the later feasibility pages, profilers and estimator scripts.
- `ntruplus/`, `threshold/`: the NTRU+ encoding and threshold-decapsulation pages.
- `puncture/`: the offline-first-message study, the four-slot and burn-on-attempt pools, and the identity-based design study in `puncture/burn/ibe/` with its N = 2048 pilots, review briefs and AI fresh-reader reports. Hardness assumptions there are symbolic; no parameter set is adopted.
- `puncture/burn/ibe/m1/`: the M1 session comparing OpenAI's December 12 mathematics release with the setup arithmetic (`session/M1.md`, `session/ADDENDUM.md`).
- `dualkem/`, `selfimprove/`: original source.
- `ticket-study-origin/`: the original two-ticket specification, harness and first-run results.
- `reviews/`: the two external reviews that redirected the work.

## Not included

- Raw text of web searches and fetched sources (formerly `research-extracts/`). It is third-party material and was removed when the repository became public; the sources are cited in `LAB_NOTES.md` and in each page.
- Signing keys, signatures and client state produced by the demo (`selfimprove/demo_out/`). The demo regenerates them.
- Compiled binaries and third-party checkouts. Pinned versions: pq-crystals/kyber `3edd5af5991927164edd4aacebfcbee00b8064e7`,
  pq-crystals/security-estimates `75c26949a902ca297b181375bfb7cfaf22cce784`, liboqs `d6f82bfb3b3b3e15e8f981045186565eeda386d7`
  (built with `-DOQS_ENABLE_KEM_CLASSIC_MCELIECE=ON`).
- Downloaded papers and the RFC 9846 text; they are cited in `LAB_NOTES.md`.
- `loop.py`, the first version of the estimator loop. It was replaced in place by `selfimprove/review.py` and no copy was kept.

The sources expect those checkouts under an `ext/` directory beside them; the build commands were run by hand and were not all recorded, so a rebuild is not guaranteed to work as is.
