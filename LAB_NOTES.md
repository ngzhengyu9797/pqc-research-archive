# Lab notes (marathon toward a KEM better than ML-KEM-768)

## Baseline (measured on this VM, pq-crystals/kyber, 2026-12-09)
- ML-KEM-768 AVX2: keypair 35.4k, encaps 35.0k, decaps 38.6k cycles (median). Ref C: encaps 193k, decaps 242k.
- pq-crystals security-estimates: Kyber768 primal beta=626, core-SVP 183 classical / 166 quantum; failure 2^-165.2; pk 1184 B, ct 1088 B.
- Tools: ext/kyber, ext/security-estimates (pure python estimator). No sage on box.

## Lap 1: candidates designed and killed (own analysis, hand estimates)
1. Ring two-error KEM (large sparse errors, coefficient domain): ring multiplication by dense r spreads each spike over all 256 coeffs -> decryption dies. With E=q/2 trick the spike is removable by scaling (x2). KILLED.
2. Strippable spikes in ciphertext u, receiver removes via matched filter using s: reliable (2^-128) only for ~1-2 spikes at n=256; each spike costs attacker ~1 bit (ct side). Gain <=5 bits. KILLED.
3. Sparse errors in NTT domain (hidden ideal I_T in pk): no spreading (slot-wise mult), but receiver must decode small+ideal; margin shrinks by q^(-dims/256); only helps key-recovery side. Gain ~5-8 bits. KILLED.
4. Chase/list decoding with FO check as CRC: +~3 sigma margin for 2^T hash checks; constant-time cost; gain ~3-5 bits. KILLED.
5. Per-key random NTT-friendly modulus polynomial: no fast transform, large expansion factor. KILLED.
6. Prime-degree inert ring module KEM (less structure): TAKEN Dec 2026 by Cobalt (cobalt769.org), NTRU-LWR over F_p[x]/(x^p-x-1).
Insight ("noise-budget wall"): inside LWE-type KEMs, any receiver-strippable hidden noise costs decryption margin at about the rate it buys security. Mechanism tricks give <=~10 bits. Published incremental gains (lattice codes E8/Leech, quantizers, PolarKyber, SMAUG-T, CTRU, Kaiburr) confirm the space is saturated.

## Prior art found this lap
- Cobalt (Dec 2026), Kaiburr eprint 2026/2730, Lattice-coded Kyber eprint 2025/1583, LWQ 2024/714, PolarKyber 2025, SMAUG-T, generative cryptography arXiv 2612.05468 (concept only), TADYL, Anthropic HAWK attack (Jul 2026, HAWK withdrawn).

## Numbers backing lap 1 (estimator runs)
- k=3,q=3329 core-SVP classical by noise variance: 0.5->167, 1.0->183, 1.5->193, 2.0->201. Doubling variance (which doubles decryption-noise variance) buys only +18 bits.
- Spikes: guess cost bits pk-side/ct-side: w=1: 2.7/1.0; w=4: 10.9/4.2; w=8: 21.9/8.4; w=16: 44.5/16.9.
- NTT-slot erasure, failure vs erased dims: 0->2^-165, 6->2^-111, 12->2^-75, 24->2^-32, 36->2^-12.

## Lap 2 (B): dual-family KEM, dualkem/dualkem.c (liboqs d6f82bf, gcc 11.4 -O3, AVX2 backends, same VM)
Construction: ML-KEM-768 + Classic McEliece, K = SHA3-256(label||k1||k2||ct1||ct2||H(pk1)||H(pk2)). McEliece is OFF by default in liboqs; enabled with -DOQS_ENABLE_KEM_CLASSIC_MCELIECE=ON.
| code part | pk B | ct B | keygen cycles | encaps median | decaps median | vs ML-KEM-768 encaps (~35k) |
| McEliece-348864 (cat 1) | 262,304 | 1,184 | 2.2e8 (1 run) | 98,494 | 193,730 | 2.83x |
| McEliece-460896f (cat 3) | 525,344 | 1,244 | 4.2e8 (1 run) | 147,924 | 324,888 | 4.21x |
3000/3000 round trips agree, 3000/3000 single-bit-tampered ciphertexts give a different key (both runs).
Other code-based encaps measured alone (liboqs speed_kem, mean cycles): HQC-1 180k, HQC-3 450k, BIKE-L1 117k, FrodoKEM-976-AES 4.15M; McEliece-348864 50k, 460896f 98k. McEliece is the fastest second family.
Not done: no security proof written, no constant-time audit, no KATs; combiner is the standard ciphertext-binding hash design, not new.

## Lap 2 (C): margin loop, selfimprove/ (run ./demo.sh, 13 s)
Parts: family.json (ML-KEM 512/768/1024 x McEliece 3 sizes), attack_model.json (sieving exponents, targets), loop.py (pq-crystals estimator -> cheapest member meeting targets -> manifest, version+1), manifest_tool.c (SLH-DSA-SHAKE-192s sign/verify via liboqs; hash-based so the update channel survives a lattice or code break), client.py (signature + strictly-newer version).
Demo result: baseline -> v1 ML-KEM-768 (182.8/165.9 bits) + McEliece-460896f; rerun -> no change; simulated sieving exponents 0.25/0.225 -> 768 drops to 156.5 -> v2 ML-KEM-1024 (219.5); replay of v1 REJECTED; forged v9 REJECTED (bad signature); exponent 0.15 -> family exhausted, exit 3.
Gaps: attack input is a hand-edited model, no attack agents; McEliece strength is the nominal category minus a manual loss knob, no ISD estimator; dualkem.c is not yet driven by the manifest; no code generation or proofs; protects future traffic only.

## Lap 3: staged, human-approved suite changes (selfimprove/demo.sh, output in demo_output.txt)
Change requested by Ng: estimator flags a review only; a human must approve before anything is signed.
- review.py (replaces loop.py): writes UNSIGNED staging/proposal.json, exit 10; never sees the signing key.
- approve.py: shows proposal, requires typed "approve <version>", then signs and publishes; anything else rejects.
- client.py update: needs root-key signature, suite in built-in family, approver recorded, version strictly newer. client.py run: runs dualkem with the accepted suite and prints it.
- dualkem.c now takes LATTICE CODE VERSION; H("v<version>|lattice|code") is hashed into every shared key (mismatch behaviour not separately tested).
Demo: no suite -> refuses to run; unapproved proposal REJECTED; v1 approved+ACCEPTED, ran ML-KEM-768+McEliece-460896f (encaps 156,636 cycles, 4.40x); simulated attack -> review flagged, client stays on v1; human declines -> nothing signed; approves -> v2 ACCEPTED, ran ML-KEM-1024+McEliece-460896f (encaps 170,972, 4.86x, ct 1,724 B); replayed v1 REJECTED; wrong-key v3 REJECTED; edited v2 with reused signature REJECTED.
Gaps: reviewer input is piped in the demo; one signer (no threshold/multi-party approval); signing key is a plain file; client state file is unprotected (deleting it resets rollback protection); no peer negotiation between two machines; attack still simulated.

## Idea test: amortized hedge (dualkem/hedge_bench.c), 20,000 messages each
McEliece-460896f once (sender 292,568 cycles incl. cold cache, 156 B), then ML-KEM-768 per message with hedge secret mixed in and ratcheted.
- full variant (hash ct too, 2 hashes): 44,848 vs 34,788 plain = 1.29x
- lean variant (one SHAKE call over h,k,H(pk)): see below
Prior art: Rosenpass (static McEliece + ephemeral Kyber, pays McEliece every handshake), WireGuard PSK mixing, Signal sparse PQ ratchet, transcript-bound combiners arXiv 2609.21273, TUF (threshold + rollback), key-transparency logs, EC/quantum canaries (none found for lattices), Darmstadt LWE challenge records (n=100, alpha=0.005 on 2026-08-10).
- lean: per message: hedged 35806 cycles, plain ML-KEM-768 34736 cycles, ratio 1.03x, ciphertext 1088 B
- lean: keys agree: 20000/20000

## Correction (2026-12-10): Classic McEliece status
Missed in lap 2: BSI notice 2026-10-01 advises against Classic McEliece for new developments after 2026 cryptanalysis (eprint 2026/1630 quasi-polynomial distinguisher, 2026/1339 key recovery on challenges, arXiv 2610.31196 assessment; BSI: no practical attack on TR-02102-1 parameter sets so far). McEliece must not be the product's second family; keep as the "withdrawn family" test case. HQC (NIST backup) measured here: HQC-1 encaps 180k, HQC-3 450k cycles -> too slow per message, fine as a once-only hedge.
Astra review (from Ng): test a pre-release checker for mixed-version rollouts against a TUF allowlist + authenticated negotiation baseline; drop novelty claim if the baseline gives the same guarantee.
Own addition: session security under a hedge depends on key lineage (which family created the hedge secret, when); a per-handshake suite allowlist does not see that.

## Astra review: source-by-source verification and self-audit (2026-12-10)
Raw fetches in astra/, searches in search14-16.txt.

Astra's citations, all checked against source: GHP KEM combiners (2018/024) ok; Rosenpass = static Classic McEliece + ephemeral Kyber, feeds WireGuard PSK ok; Cryptol, EasyCrypt ok; RFC 5698 (DSSC) ok; SDC arXiv 2404.01808 ok; TUF ok; downgrade resilience 2016/072 ok; draft-acosta-crypto-agility-manifest-02 (individual draft, explicitly no negotiation, no authority to modify systems) ok; BSI note (dated 29 Sep, published 1 Oct 2026; no practical attack on TR-02102-1 sets; HQC/ML-KEM/FrodoKEM unaffected) ok; NIST HQC selection Mar 2025, final expected 2027 ok; RFC 8446 KeyShareEntry key_exchange<1..2^16-1> ok.
Astra imprecision: "roughly 2x target" was my estimate, not Ng's requirement ("close to Kyber").

McEliece numbers: Weis 2026/1984 conditional 2^89-2^98 bit ops per run free memory, 2^107-2^117 sqrt-memory, 2^117-2^128 full-memory; 1 or 100-1400 runs; only toy challenges (TII-253/254) actually recovered. arXiv 2610.31196: cost model spread ~30 bits; not a demonstrated attack.

Missed earlier, found now:
- 30 Nov 2026 Anthropic "Galactic quasi-polynomial quantum algorithms for integral and module lattices" (github anthropics/formal-math, Lean-checked). Targets exactly ML-KEM's structure (small-rank modules over power-of-two cyclotomics), asymptotic in ring degree n; ML-KEM fixes n=256. Not practical (>2^1000 quantum ops for ML-KEM-512 per CIRG). Unstructured LWE (FrodoKEM) and HQC out of scope. Cloudflare moved full-PQ date 2029->2027. => "family" tags must be finer than "lattice": structured-module vs unstructured.
- HQC v5.1 (Oct/Nov 2026) raised weights to offset minor cryptanalysis; liboqs has v5.1. Remeasured here (build_hqc): HQC-1 encaps 177k / decaps 622k; HQC-3 keygen 253k / encaps 489k / decaps 1.26M; HQC-5 encaps 690k. ML-KEM-768 encaps 35.4k. HQC-3 = 13.8x per encaps. Sizes HQC-3 pk 4,514 B ct 8,978 B (fits TLS key share).
- Key-history "gap" is NOT my observation: ePrint 2026/1703 sec 6.5-6.6 ("migration policy should record the provenance of resumption credentials"), SSRN 7362158 (PSK "cryptographic lineage" metadata). Withdraw as novelty.
- Hedge = PSK mixing + ratchet: prior art RFC 8784 (IKEv2 PPK), RFC 9973 (TLS cert + external PSK, Jul 2026), draft-smyslov-ikev2-qr-alt, Rosenpass, Signal SPQR, Apple PQ3 amortisation. Not novel. Also unreported limit: hash ratchet needs in-order lossless delivery or resync.
- Checker prior art: ePrint 2026/819 (Tamarin, topology + migration policies -> lemmas), Agile Cryptography UC (2022/1367), MLS ReInit upgrade partial order + 100% readiness (Marmot #537). Not read in full; unknown whether any tags assumption families.

Reasoning result: a pre-release checker and a TUF allowlist are not rivals; the checker's output is an allowlist. Any policy the checker approves is expressible in the baseline, so runtime guarantees are identical when the list is right. Checker value = catching operator error (lint). No mechanism forces a stale peer; guarantee is one-sided (updated peer refuses) and fleet cutoff time = metadata expiry interval, traded against refused offline peers. Baseline's structural blind spot = secrets that outlive the handshake (tickets, PSKs, hedges); TLS binds tickets only to the KDF hash.
Build note: main liboqs build dir is a minimal build without HQC; HQC lives in ext/liboqs/build_hqc.

## Two-ticket lap: selective ticket enforcement vs stock vs flush-all (2026-12-10)
Files: tickets/TWO_TICKETS.md (spec), tickets/harness/{tk.c,run.py,matrix.py,matrix_1000.log,results_1000.json,go_result.txt}.
Stack: OpenSSL 3.5.10 + oqs-provider (commit 976b509) + liboqs; Go 1.27.5 for the Go check. Built under tickets/ext/.
Workload: 1000 sequential clients on loopback, single-threaded server, one run. 30% hold ticket B (x448_hqc3), 70% ticket A (X25519MLKEM768);
50% of clients have the new policy. Phases: P1 issue -> switch -> transition reconnect -> steady reconnect. Mix chosen by me.
HYPOTHETICAL withdrawal: ML-KEM-768 withdrawn. Real events replayed as no-withdrawal: BSI Oct (no ticket depends on McEliece), Nov lattice (watch only).

Transition phase, per 1000 connections (prohibited = uses the spec forbids; eligible = 307 clean tickets, or all 1000 in R1/R2):
| case | mode | prohibited accepted | eligible resumed | full handshakes | p50/p95 us | server cpu us/conn |
| R1 BSI replay (dhe+0RTT) | stock / flush / selective | 0/0/0 | 1000 / 0 / 1000 | 0 / 1000 / 0 | 1416/5056, 1966/5861, 1139/3313 | 992 / 1243 / 924 |
| R2 Nov replay (psk_ke) | stock / flush / selective | 0/0/0 | 1000 / 0 / 1000 | 0 / 1000 / 0 | 767/1286, 1893/5249, 969/1360 | 427 / 1156 / 435 |
| H-A dhe, no 0-RTT | stock / flush / selective | 0/0/0 | 307 / 0 / 307 | 0 / 1000 / 0 | 3344/7802, 3920/8089, 3292/6832 | 1828 / 2098 / 1719 |
| H-B2 dhe+0-RTT, clients lack policy | stock / flush / selective | 352 early / 0 / 0 | 307 / 0 / 307 | 341 / 1000 / 341 | 3581/6750, 3755/8801, 3721/8441 | 1808 / 1913 / 1882 |
| H-C psk_ke | stock / flush / selective | 341 / 0 / 0 | 307 / 0 / 307 | 352 / 1000 / 693 | 1215/6159, 3774/7626, 3652/6904 | 830 / 1989 / 1451 |
| H-D real-time break | stock / flush / selective | 693 / 0 / 0 | 307 / 0 / 307 | 0 / 1000 / 693 | 3297/6968, 3867/7158, 3880/8784 | 1754 / 1956 / 2088 |
| H-F coarse label "lattice" incl. Frodo | selective | n/a (no approved group left) | 0 | 1000 | | |
Steady state: all modes converge, except stock psk_ke keeps 341 prohibited sessions per round (renewed tickets inherit the lineage).
In H-B/H-B2, 693 (unaware) or 341 (aware) tainted 0-RTT flights were sent regardless of server mode: only the client can stop that.

Library findings:
- OpenSSL: with 0-RTT enabled and anti-replay on (default), tickets are stateful and the decrypt-ticket callback is NOT called
  (ssl/statem/extensions_srvr.c tls_parse_ctos_psk). Confirmed by test: a flush rule in the callback had no effect. Policy must act on the session cache instead.
- OpenSSL: a renewed ticket gets time = now (statem_srvr.c), so a lineage has no total lifetime. Source read only.
- Go 1.27.5: default server resumes ticket A after CurvePreferences change (always with fresh exchange); WrapSession/UnwrapSession + SessionState.Extra
  implement the selective rule (go_result.txt). Go TLS 1.3 createdAt also looks reset per ticket (grep only, not executed).
- With 0-RTT, a stale client that leads with the withdrawn group gets HelloRetryRequest and a full handshake every time (341/round in steady state).
Verdict: no new protocol. Default configs (fresh exchange, no 0-RTT) already decide correctly by changing the group list; flush-all is pure cost there.
Selective enforcement only matters for psk_ke, 0-RTT, or a real-time break, and existing hooks implement it server-side with no wire change.
Limits: loopback, one run, noisy p95, no concurrency; the two papers not read in full.

## Two-ticket lap saved (2026-12-10)
Case study with corrected harness (fail-closed history, client cert verification, independent check.py, 0-RTT sent/accepted split) lives in repo ngzhengyu9797/tls-ticket-provenance-study. Counts unchanged from the first run; check.py: 0 mismatches over 27 runs. Papers 2026/1703 and 2026/819 read via opencryptology.org copies (tickets/oc*.txt): Roy 6.12 is direct precedent; Ajith et al. is topology-level Tamarin with no ticket handling.
