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

## Recovery lap (2026-12-10): calculation only
recovery/FEASIBILITY.md. Full HQC-3 exchange = 2,002k cycles + 13,492 B = 27.2 ML-KEM-768 messages of CPU; <=10% CPU needs N>=272. Limits: exposed receiver must send before recovery; exposed sender can recover with zero replies if it holds an unexposed receiver key. Gap vs periodic-complete-exchange baseline: one-way to unreachable receiver, sender exposed. Fix = URKE (ePrint 2018/296), also Zerion PCS_DESIGN (snippet only). Verdict: close; open lead = receiver-only key update for never-replying receiver (unchecked).

## Primitive-design lap (2026-12-10): HQC-3 profile, before any build
Recovery branch closed per Astra review 3 (its cites 2003/083, 2020/1548 exist with matching titles/abstracts; not read in full; PQXDH 4.6 not re-read).
CORRECTION: earlier HQC-3 figures (253k/489k/1.26M) were speed_kem MEANS on an unpinned noisy VM (stdev > mean). Pinned-core medians, same liboqs build (primitive/hqc_profile.c, mlkem_ref.c):
HQC-3 keygen 171k / encaps 329k / decaps 807k; ML-KEM-768 33k / 34.7k / 44.2k. Ratio encaps 9.5x, decaps 18x. (Recovery FEASIBILITY.md used the old means; with medians a full exchange = 1,307k cycles = 16.6 ML-KEM messages, 10% CPU at N>=166. Verdict unchanged.)
Per-operation medians (cycles): dense GF(2) poly mult (n=35851) 72.8k; write sparse support to dense vector (constant-time scan) 29.6k; expand h from seed (SHAKE256 4.5 KB) 28.6k; H(ek) 29.5k; hash J over ct 57.8k; sample support 7.2k; encode 3.9k; RM+RS decode 143k; hash G 2.2k.
Encaps 329k = 2 mult 146k (44%) + 3 writes 89k (27%) + hashing/expansion/sampling 82k (25%) + encode 4k.
Decaps 807k = re-keygen from seed 169k (21%) + re-encrypt 294k (36%) + decode 143k (18%) + mult 73k + write y 26k + H(ek) 29k + J 58k.
Not required by security: decaps regenerating key pair + H(ek) (storage choice, ~224k), re-expanding h and H(ek) per encaps for a cached peer key (~58k). Published best engineering: AVX-512 work claims gap to ML-KEM 5.6x (doi 10.1145/3803627.3805815, abstract only).
Why n is large: ISD security depends on weights (w=101, wr=we=114), ~independent of n. n is set by correctness: noise x*r2 - y*r1 + e has bit error rate p ~ 0.363 at n=35851 (binomial approx), BSC capacity 0.055; code rate used 192/35840 = 0.0054 (~10% of capacity).
Shannon ceiling for key-agnostic decoding: n*C(p(n)) = 192 at n ~ 21,300 (zero failure margin) => at most 1.7x shorter; real codes with 2^-192 failure far less. "Better code" direction killed.
Larger field F_q: per-symbol capacity rises a lot, but ring length n (in symbols) is still ~ w*wr and w does not drop => more bits. Killed by arithmetic (not checked against literature).
Key-aware decoding (receiver knows x,y => MDPC-style): prior art Ouroboros (2017), "HQC Beyond the BSC" (ePrint 2025/648: shorter codes exist non-constructively; failure-rate model open), BIKE, SLEEK (ePrint 2026/2512, QC-MDPC with closed-form DFR; abstract only). BIKE-3 r=24,659 => only ~1.45x shorter than HQC-3.
Kaiburr (ePrint 2026/2730, abstract only): ML-KEM scaled to higher MLWE hardness; proposes FrodoKEM+Kaiburr hybrid.
Conclusion so far: Hamming-metric quasi-cyclic family floor ~3-5x ML-KEM encaps by any route found.

## Amendment (Astra review 4): the "3-5x floor" above is NOT a floor
It is my estimate for the routes examined only. Arithmetic: HQC-3 encaps 329k - 2 mult (146k) = 183k = 5.3x ML-KEM-768 encaps even with free multiplication. Cabral, Faz-Hernandez, Lopez (APKC 2026, doi 10.1145/3803627.3805815, abstract only): AVX2 gap 9.5x -> 5.6x with AVX-512; an implementation measurement, not a bound.

## Lap B (2026-12-10): smaller-ring Module-LWE feasibility, calculation only
Sources read: CIRG statement 1 (full, incl. footnotes 1-3); Rudraksh arXiv 2501.13799v1 sections 3-4 + Table 1; Scabbard arXiv 2409.09481 (Espada design 3.2, Table 3 params, Table 4 timings). Local text copies in primitive/*.txt.
CIRG: attack time n^(poly(k) log n), quantum, degree n rank k; > 2^1000 quantum ops even for ML-KEM-512; speedup is asymptotic in n; ML-KEM scales k at fixed n=256. No classical improvement, none on unstructured lattices.
Rudraksh Table 1 (Category 1 only): poly32 l=21 q=31873 B=4 fail 2^-113; poly64 l=9 q=7681 B=2 2^-128; poly128 l=4 q=3329 B=1 2^-179; Kyber512 2^-139. Not explored below n=32 (failure). Hardware/ASCON target.
Espada medium (their NIST-3 label, PQ >= 2^128): MLWR n=64 l=12 q=2^15 p=2^13 eta=3 B=4, fail 2^-167, pk 1280 B. AVX2 on i7-6600 (kilo-cycles, their Table 4) Espada 203/215/210 vs Kyber 41/53/40 => ~4-5x Kyber (Toom/Karatsuba, not NTT).
ML-KEM-768 profile (primitive/mlkem_profile.c, pinned core, median cycles): encaps 34.8k, decaps 44.5k, PKE enc 23.0k, PKE dec 2.1k; gen matrix A (2304 coeffs, SHAKE128 x4 + rejection) 12.2k; 4 noise polys 1.7k; NTT of 3 polys 0.75k; one row inner product 0.24k; inverse NTT 0.26k; SHA3-256(pk) 7.8k; SHAKE256 1120 B 7.7k.
=> all ring arithmetic in encaps is < 3k cycles; matrix expansion is 35%, hashing pk/ct ~45%. Smaller ring cost = PRG output: matrix has N^2/n coefficients (N=768): 2304 / 4608 / 9216 / 18432 for n=256/128/64/32.
PRG (primitive/prg.c): AES-256-CTR (AES-NI, no VAES on this CPU) 4.7k/9.4k/15.5k/27.7k cycles for those sizes, keystream only; SHAKE128 single stream 33k/67k/135k/269k.
Estimates (primitive/smallring_est.py, pq-crystals script): n=128 l=6 q=3329 B=2: fail 2^-42.5 (dv=5), 2^-47.9 (dv=6); q=7681 l=6: fail 2^-218 but core-SVP 164/148; q=7681 l=7: 197/179, fail 2^-190, pk 1488, ct 1328. n=128 l=6 q=3329 with 2 v-polys (2-column secret, Frodo layout): fail 2^-165.2 = ML-KEM-768, core-SVP 183/166, pk 2336, ct 1088.
Reduction (own derivation, matches Peikert-Pepin 2019 abstract/slides): even half of a degree-256 rank-3 sample is a degree-128 rank-6 sample => small-ring problem no easier than ML-KEM-768's (with 6 samples). One-way only.
Cost estimate n=128: encaps ~56k (1.6x: +12.2k matrix, +7.6k H(pk), +1k arithmetic), decaps ~58k (1.3x). n=64: ~96k / ~83k. AES matrix: ~45k / ~47k but helps ML-KEM equally (Kyber-90s).
VERDICT lap B: STOP by Astra's rule. No attack separates designs; no construction idea beyond degree/rank/Frodo columns/faster PRG. One page: primitive/SMALL_RING.md.
Keep: ML-KEM-768 ring arithmetic ~3k of 35k cycles; Keccak 58% encaps / 65% decaps. Speed budget is hashing + seed expansion, not algebra.

## NTRU Prime lap (closed, STOP) — see ntruprime/NTRU_PRIME.md
- Same core 6 rdtsc medians: ML-KEM-768 33.0k/34.3k/44.0k; sntrup857 1,257k/91.7k/102.1k; ntrulpr857 (hand-built) 88.2k/107.6k/135.4k.
- p=857 components: mult Rq 27.7k, mult R3 19.7k, inv R3 153k, inv Rq 944k, randombytes 3428B 24.8k.
- Gap = multiplication count x non-NTT multiplication cost. The ring choice explains the cost but sets no cycle floor (Astra correction). No new construction.
- ntrulpr857 figures provisional (no KAT). Batch keygen 156,317 is sntrup761, amortized, authors' machine; not a same-machine ratio; irrelevant to LPRime.
- sntrup857 keygen with both inversions free: 160,758 cycles = 4.9x ML-KEM-768.
- Rejected idea: shared-denominator ephemeral quotient keys (no forward secrecy beyond key reuse).
- Gotcha: never pkill -f with a pattern that appears in the shell's own command line. Benchmarks are ~1.6x off while SUPERCOP runs on another core.

## Open-question search (see openq/OPEN_QUESTIONS.md)
- Q1 validity check without re-encryption / few secret-dependent checks (2025/299 Prop. 1; In Mid-Stream CiC 2026). Recommended obstacle.
- Q2 provable decryption-failure security at Kyber's modulus (2025/1562 fn 4; 2025/1997). Perfect-correctness estimate: rank 4 CBD1 q=12289 -> 202/200 bits, pk 1824, ct 1888.
- eprint.iacr.org PDFs return HTML from this VM; opencryptology.org/<year>/<num>.pdf works.
- Q1 validity rule (openq/VALIDITY_RULE.md): only provable two-direction rule = recover (r,e), check membership = NTRU/POLKA. Distance-to-lattice rule gives direction 1 only. Stopped before parameters.
- Q1 closed for this candidate only (corrections applied: distance test not shown equivalent, not shown wrong; ideal accept bit is a function of pk,c; tiling/trapdoor-permutation remarks are conjectures). Reopen only with a cheaper predicate + reduction from finding a disagreement to a stated hard problem.
- Q2 update: Stehle 2026/3104 proves delta = 2^-163.86 for ML-KEM-768 K-PKE; correctness gap closed. Masking lap (openq/MASKING.md): Scabbard advantage = LWR + power-of-2 moduli + small CBD; no further sound change found; Topaz (2026/459) is prior art for sum-of-uniforms + public validity check. Stop.
- Masking lap closed. Sampler rejected for lack of a security argument (security unclaimed). Sable decoder is 4.3% of order-3 decaps: decoder-only gains cannot buy an order. Topaz decoder parked as open lead. Devin laps paused; resume only with: one change to encaps/decaps + the security property it buys + whole-KEM cost calculation.
- Exact-u variant (openq/EXACT_U.md): +192 B removes only the 1,536 A2B interval tests on u, replaced by published random-linear-combination zero tests. No distinct protected operation disappears. Stopped at paper analysis.
- Exact-u closed at paper stage: Coron et al. 2021/1615 already checks compressed u arithmetically (per Ng/Astra's read); +192 B also enters J(z||c) every decapsulation.
- Construction lap (openq/RECOVERED_RANDOMNESS.md): recover-randomness design = published NTRU-HRSS + CGTZ masking; only new element is cubic-identity check (Lemma A/B, unreviewed). Obstacles: 700-coefficient masked decode; modulus conflict (2^k decode vs prime NTT/exact check). Stopped on paper.
- Construction lap closed. Same-implementation ceiling: free ternary check leaves 2,534k > 1,758k (order 2) in CGTZ. Cubic exact for odd prime powers too. Lemma A/B and masking claims unproved. Screen kept: must save work outside the ternary check.
- Toy 17x17 grid (geom/TOY_GRID.md): independent 6 mults (optimal, proved), one-axis joint 5 mults (optimal for one-axis, proved), any layout >= 4 (proved); 2-D mixing layouts not exhaustively searched. Saving is from multi-level packing, not 2-D geometry.
- Toy grid archived: 5 = verified upper bound; one-axis optimality and >=4 lower bound conditional on my normal-form argument; independent depth 3 / spacing 8 vs packed depth 5 / spacing 3. Geometry reopens only with a KEM where protected decoding is a large share of cost.
- Topaz decoder budget (openq/TOPAZ_BUDGET.md): undeterminable from published evidence (no implementation, no timings, no randomness counts). Proxy from Bos Kyber768 CPA decryption gives a positive budget of 2,730k vs 9,102k decoder at order 3 (needs ~3.3x), labelled not a Topaz figure. Sender proof + 33.4 KB ct keep it outside the KEM goal.
- NTRU+864 encoding lap (ntruplus/NTRUPLUS_ENCODING.md): free-r variant removes masked CBD+NTT, swaps equality test for ternary check, keeps hash/G/mod-3 decode; failure 2^-340 -> ~2^-167.5 for key-independent chosen r (fail.py, reproduces spec figures within 2 bits), worst-case correctness lost. Dependency: r=CBD(H(m)) is the ACWC2 correctness mechanism. Closed.
- NTRU+ free-r corrections: Theorem 3.2 (fresh r, worst case over m) still holds for its own experiment; what is lost is the KEM proof's r = r'' check (Fig. 14). Replacement check needs an inverse NTT; new key hash absorbs r, net cost open. 2^-340 / 2^-167.5 / 2^-164.86 are different experiments and do not rank the KEMs. Branch closed.
- Two-device decapsulation (threshold/TWO_DEVICE.md): Ta et al. Scheme A-768 = 217 rounds + opening, trusted-dealer preprocessing, semi-honest. Dependency: FO check needs encryption randomness, so one encapsulation forces joint check, public validity (28-33 KB ct), or decrypt-before-validity. Route 3 (endpoint does FO locally, 1 round trip, standard ML-KEM sender) is published as Ladon with a trusted endpoint. Closed.
- Fallback prehash (threshold/FALLBACK_PREHASH.md): K_reject = SHAKE256(z || SHA3-512(c)) cuts Ta Scheme A-768 from 217 to 72 rounds (estimate). No verbatim theorem; Barbosa-Huelsing 2023/755 Games 1,3,4 give the hop, term 648 q^3/2^512. Decapsulator not FIPS 203. Scheme B already uses a public ciphertext digest. Performance observation, not a primitive.
- Offline first message (puncture/OFFLINE_FIRST_MESSAGE.md): pool needs 2^30 keys = 1.27 TB for 2^-20 loss after 1,024; lattice BFKEM (Cini et al.) sk 19-47 GB, ct 17-40 KB, conditional CCA; Susilo et al. asymptotic selective CPA only. Candidate: Bloom redundancy over shared-matrix pool with mKyber randomness reuse, k=4: 131,072 keys (144 MiB), ct 1,472 B, ~1.2x sender [E]; unproved, novelty unverified.
- Offline first message, second pass: slots = hash of u (not of the seed), full four-slot re-encryption check before erasure, explicit rejection; 1,472 B, ~1.1-1.3x [E]. Alwen et al. 2022/1046 used directly: 2,948 B, 2.8x Kyber768 [C from P], Theorem 2 QROM adaptive corruptions via left/right doubling. Sketch: honest slots are RO outputs so reduction fixes them upfront (no commitment problem). Targeted-delivery attack if adversary sees Carol's ciphertext first.
- Four-slot proof (puncture/FOUR_SLOT_PROOF.md): planting has zero simulation loss (B gets u* before A starts, programs Hs). Cini Thm 10 not verbatim (semi-correctness fails for inconsistent-slot C; delta charged per hop). Direct bound: 2 Adv_P4 + qG/2^256 + qD/2^gamma + (qG+1) N delta. Classical ROM, unreviewed.
- Four-slot prototype (puncture/proto, FOUR_SLOT_BENCH.md): sender 25.1-31.3k cycles fresh slots vs ML-KEM-768 33.9k (0.74-0.92x), 20.7k hot, 38.9k with A^T regenerated (1.15x); same-precomputation single key 8.4k. Receiver 38.1-38.5k vs 38.0k. Pool gen 0.6 s, hash 0.8 s. Alwen mKEM rerun locally: 63.0k/96.0k/364.3k for n=1/2/10.
