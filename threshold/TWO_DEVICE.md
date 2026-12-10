# Two devices sharing a decapsulation key: can one sequential exchange be removed?

Status: CLOSED AT PAPER STAGE. The gain I can name is already published (Ladon). Nothing built.
Sources read: Ta et al. (ePrint 2026/2220) abstract, sections 1-2, 4-5 in part, Table 1, Appendices C-D; Ladon
(Sedghighadikolaei, Hoang, Yavuz, IEEE S&P 2027 preprint) abstract, section 1, 4.3-4.4, Tables 2-4; Amber workshop
slides and preview (search extracts only); KEM combiners (Giacon, Heuer, Poettering, PKC 2018) abstract.

## Setting
Devices A and B. A is the endpoint: it receives the ciphertext and ends up holding the session key K. B holds only
its long-term share and must erase everything else after each run. An observer records the ciphertext and later
copies ONE device's long-term share. Assumption common to every row below: the A-B link is private and
forward-secret (if its traffic can be decrypted later, each approach fails), and per-session values are erased.

## Comparison
| | Threshold ML-KEM-768 (Ta et al., Scheme A) | Two ML-KEM-768 encapsulations + combiner | Threshold-designed: Amber | Threshold-designed: Ladon |
|---|---|---|---|---|
| Sender cost | 1 encapsulation (about 34k cycles, my earlier measurement) | 2 encapsulations (about 69k, same measurement doubled) | not found for the sender; TIBE + one-time signature | 0.158 ms passive variant, 16 ms active variant (authors' machine) |
| Ciphertext / public key | 1,088 / 1,184 B | 2,176 / 2,368 B | 28,544 / 6,688 B (slides, T=32, N=64) | 5,970 / 5,660 B |
| Device exchanges after the ciphertext arrives | 217 online rounds + 1 output opening | 1 round trip (A forwards c_B, B returns K_B) | 3 rounds | 3 rounds, then the endpoint finishes locally |
| Preprocessing | Trusted dealer supplies one-time correlated randomness per decapsulation | none | not checked | offline masks; trusted authority at setup |
| Security level | Category 3 | Category 3 (each) | 128-bit, bounded decryption queries (2^46) | 128-bit and 256-bit sets; 30-bit modulus |
| Trust model | static semi-honest, fewer than t corrupted | each device is an ordinary CCA-secure ML-KEM decapsulator | active corruptions | committee passive or active; the ENDPOINT (a TEE) is trusted |
| Who learns K | reconstructed to the recipient | A | recipient | the TEE |
Flags: Ta et al.'s abstract says 218 and their Table 1 says 217 (217 + the output opening). Their experiments are
(2,3); I did not confirm a 2-of-2 instantiation in the paper. Their communication is about 1,050 KB per party.
The combiner row's 2x sender is not measured as a combined scheme. A shared public matrix would cut it to roughly
1.64x by my earlier profile (matrix expansion 12.2k of 34.3k) [estimate], and is no longer standard ML-KEM.

## Why Scheme A needs the rounds: the dependency
The FO check re-derives the encryption randomness from the decrypted message m and re-encrypts. Whoever can run
that check alone knows m, hence K. So with ONE encapsulation there are three ways out:
1. Nobody runs the check alone: hash, sampler, comparison and fallback hash are computed jointly (Ta et al.).
2. Validity is publicly checkable: proof or signature in the ciphertext (Amber 28.5 KB; Topaz 33.4 KB).
3. Someone learns the decryption before validity is known.
Giving each device its own randomness (two encapsulations) avoids all three, at 2x sender cost.
This trichotomy is my argument, not a theorem.

## The change that removes the exchanges (route 3)
Before (Scheme A): A and B hold shares of s; 217 rounds jointly compute decode, G, sampling, re-encryption,
comparison, J(z||c), selection; K opened to the recipient.
After: s = s_A + s_B. A sends u to B; B returns d_B = s_B^T u; A computes m' = Decode(v - s_A^T u - d_B) and runs
the ordinary FIPS 203 check and key derivation locally (re-encryption uses only the public key). One round trip.
Sender, public key and ciphertext are exactly ML-KEM-768.
- Justification offered: A is to hold K anyway, and K is a public function of m and the public key, so hiding m
  from A buys nothing against the stated observer. After a later copy of s_A (or s_B), the other share still
  masks s.
- What would need proving: IND-CCA against an outsider with a decapsulation oracle who later receives one
  long-term share, given erasures and a private forward-secret link. Unproved.
- What it does NOT preserve: security against an endpoint that is observed while running. A forwards u before
  validity is known, so chosen ciphertexts turn B into an oracle for s_B^T u (three unit-vector queries expose
  s_B). Rounding B's answer inside a small joint computation (as Ladon does) still leaves a decryption oracle for
  the unchecked scheme, against which key-recovery attacks are known (from memory; not re-derived). Scheme A's
  semi-honest model does protect a corrupted share-holder's view; this change gives that up.

## Prior art, and decision
Ladon already does this: the committee performs only the linear decryption step (3 rounds, with joint rounding),
and the endpoint performs the FO re-encryption and comparison locally. It states the price openly: the endpoint is
a trusted execution environment, and the scheme is "not a general-purpose threshold KEM". My two-device version
is that idea specialised to an endpoint that also holds a share and to unmodified ML-KEM-768. That is an
engineering specialisation with a weaker endpoint, not a new primitive.
What stays open: a single-encapsulation design in which each device's interface is safe against chosen ciphertexts
without a public proof. By the dependency above I see no route, but that is a failed search, not an impossibility
proof. STOP.
