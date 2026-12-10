# Open KEM design questions stated by researchers (two found with solid evidence; third is thin)

## 1. Ciphertext validity without re-encryption, with few secret-dependent checks
Passages (full papers read):
- Hövelmanns, Hülsing, Majenz, Sisinni, "(Un)breakable curses", ePrint 2025/299, sec. 1.1: for derandomized randomized
  PKEs "any range check ... must involve computing the hash of the decrypted message (see Proposition 1). Thus, for such
  KEMs the side-channel attack surface ... is unavoidable." And: "It is an open question whether the approach also applies
  to NIST alternate candidates NTRU prime, BIKE and HQC."
- Pay, Peters, Standaert, "In Mid-Stream", IACR CiC 3(1), 2026, sec. 6: "this raises the question whether one could
  minimize the amount of norm checks, or enable non constant-time implementations that stop computing on sensitive data
  as early as possible"; "it of course remains interesting to check whether other schemes, possibly based on other
  assumptions, allow a scarcer use of implementation-level countermeasures."
- PQCSA D1.3 (Nov 2025), sec. on side channels: "One other open problem would be to design new post-quantum algorithms
  that are inherently resistant to side-channel attacks".
Later work: In Mid-Stream (2026) shows POLKA's norm-check flag leaks the long-term key; not resolved. No follow-up found
  for the NTRU Prime/BIKE/HQC question (one search, not exhaustive).
Closest constructions: NTRU-HPS/HRSS (deterministic, rigid, perfect range check); POLKA (PKC 2023; n=1024, 16-bit q,
  authors' Cortex-M4 counts: encrypt 880k vs Kyber 957k, decrypt 2,571k vs 708k).
Security benefit vs ML-KEM-768: smaller key-recovery surface under power/EM leakage (re-encryption attacks). Not a
  black-box benefit.
Why near ML-KEM speed is plausible: dropping re-encryption removes work (PKE encrypt is about 23,000 of ML-KEM-768's 44,500 measured
  decaps cycles here); POLKA unprotected encryption is already at Kyber's level on the authors' platform.
Mathematical obstacle: a validity predicate for c that (a) accepts exactly honest ciphertexts, (b) is evaluated before
  or with minimal use of the secret key, (c) does not hash the decrypted message. Proposition 1 forbids (c) for
  derandomized randomized PKE, so the scheme must be natively deterministic/randomness-recovering.
  Geometry link: (a) is "is c within a fixed radius of a lattice point", a decoding-region membership test.
Smallest ruling-out calculation: for a randomness-recovering LPR/NTRU-type scheme at ML-KEM-768 security, count the
  secret-dependent operations before the accept/reject bit is fixed, and compute the modulus needed for the norm check to
  be exact (no false accepts). If exactness forces POLKA-size parameters (n=1024, 16-bit q) the speed target is lost.

## 2. Provable decryption-failure security at ML-KEM's modulus
Passages (full papers read):
- Barbosa, Kannwischer, Lim, Schwabe, Strub, ePrint 2025/1562, footnote 4: "Proving the claim that the heuristic bound,
  which is computed over a simplified distribution, applies to ML-KEM is an open problem. Our new bound provably applies,
  but it is significantly larger than the heuristic one." Table 1: ML-KEM-768 provable 2^-80, heuristic 2^-164;
  FrodoKEM-976 provable 2^-199.
- Majenz, Sisinni, ePrint 2025/1997, end of sec. 4: "there is a limitation in our proof that prevents us from applying it
  to concrete instantiations. The parameter sets used to instantiate KYBER employ a modulus q in Omega(n log n), whereas
  our reduction requires the modulus to be in Omega(n log^2 n)."
Later work: arXiv 2609.09983 (Sept 2026, abstract only read) certifies 2^-164.81 for honest decapsulation in an idealized
  model; it states it is "not an adaptive delta-correctness result". Partly resolved; the adversarial (FFP-NG) case is open.
Closest constructions: NTRU LPRime and NTRU-HPS (perfect correctness), FrodoKEM (provable bound), Chiral-ZF (unreviewed
  Zenodo preprint claiming a zero-failure Module-LWE variant; abstract only).
Security benefit: the failure term leaves the CCA bound; failure-boosting attacks are excluded by proof. No attack on
  ML-KEM-768 is known here, so the benefit is assurance, not margin.
Speed: same NTT arithmetic. My estimate (openq/perfect_est.py, core-SVP classical primal/dual):
  ML-KEM-768 183/181; perfectly correct rank 3, CBD1, q=7681: 150/148; rank 4, CBD1, q=12289: 202/200 with
  pk about 1,824 B and ct about 1,888 B (u uncompressed, v compressed to 3 bits; sizes are my arithmetic) (vs 1,184 / 1,088). So perfect correctness costs about +54% / +74% bytes.
UPDATE: Stehle, ePrint 2026/3104 (read: abstract, intro, Table, Theorem 2): proves in the (Q)ROM, no computational
  assumption, Lean 4 verified: fixed-message failure <= 2^-164.86 and K-PKE delta-correct (HHK17 sense) with
  delta = 2^-163.86 for ML-KEM-768. The correctness gap of 2025/1562 fn 4 is closed up to one bit. Only the separate
  FFP-NG question (2025/1997) remains, with its own definition.
Smallest ruling-out calculation: done above for the perfect-correctness route; it is a parameter choice with prior art,
  not a new primitive. The open part is a proof, not a construction.

## 3. Thin: hardness of structured vs unstructured lattices
PQCSA D1.3: "Another open problem is the estimation of the security of the structured variants of lattice problems."
Explicit, but two earlier laps (smaller ring, NTRU Prime) found no route near ML-KEM speed and no measurable separation.
Not recommended.
