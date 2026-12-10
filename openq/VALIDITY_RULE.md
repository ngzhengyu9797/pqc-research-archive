# Validity rule for a KEM without re-encryption: one-page assessment (reasoning; nothing measured)

## Setting
Public matrix/ring element A over Z_q, small set S (e.g. coefficients in [-B, B]).
Honest encryption is deterministic on input (r, e) in S x S:  Enc(r, e) = c = A r + e mod q.
Range = { A r + e : r, e in S }. Shared key = H(r, e, c).

## Candidate rule
Accept c iff the trapdoor decoder returns r with (i) r in S and (ii) e := c - A r mod q in S.

Direction 1 (honest passes): needs the decoder to return the right r for every (r, e) in S x S, i.e. S x S lies
  inside the trapdoor's decoding region. This is the usual worst-case correctness bound.
Direction 2 (accepted => honest): immediate. If the rule accepts, the recovered (r, e) is in S x S and
  c = A r + e holds by the definition of e. So c = Enc(r, e). No geometry is needed for this direction; it comes
  from recomputing e from c, not from the shape of the decoding region.

## A purely geometric rule has no argument for direction 2
"c is within distance T of the lattice {A r}" accepts A r' + e' with e' small but r' arbitrary, and (for a decoding
region larger than S) e' outside S. An out-of-bounds representation does not by itself prove c is outside the honest
range: the same c might have another representation with both parts in S. Supported conclusion: the distance test
has NOT BEEN SHOWN equivalent to honest-range membership. Exact membership does not logically force recovering
(r, e); recovery is only how the rule above proves it.

## Could geometry remove the check entirely? (every ciphertext valid) -- CONJECTURES, archived; the stop decision does not depend on them
If the sets A r + S tiled Z_q^n, the range would be everything and no check would be needed (trapdoor permutation).
- For S a cube: Hajos' theorem (lattice cube tilings have a triangular basis, up to coordinate order; cited from
  memory, not re-read) means the tiling lattice is decodable with public information. No one-wayness.
- For a non-cube S that the sender can sample publicly: I have no proof either way. A lattice trapdoor permutation
  is a long-standing open problem; not a calculation I can run.
- A public (no secret key) test that separates the range from other ciphertexts with noticeable advantage would
  distinguish LWE-type ciphertexts from uniform. For rings with search-to-decision reductions that breaks one-wayness.
  So the secret key must be used in the check. (My reasoning.)

## Difference from existing constructions: none
- NTRU-HPS/HRSS: c = h r + m; decrypt m with f, compute r = (c - m)/h, accept iff (r, m) in the sampling sets
  (2025/299 Fig. 21, P_priv). Same rule with A = h and the trapdoor f.
- POLKA (2022/873 sec. 4.1, steps 4-7 and "Rigidity"): recover e2 from mu mod p, r = (c2 - e2)/b, e1 = c1 - a r,
  accept iff all three norms <= B. Its rigidity argument is word for word direction 2 above. POLKA adds masking by a
  fresh dummy ciphertext; In Mid-Stream (CiC 2026) shows the accept/reject flag still leaks the long-term key.
- Proposition 1 of 2025/299 only covers Der[PKE, G]; the rule above avoids it by being natively deterministic,
  as NTRU and POLKA already do.

## What still touches secrets
Trapdoor decode (uses sk), c - A r (uses recovered r), two membership tests. The ideal accept bit is a function of
(pk, c) only; the secret key merely helps compute it efficiently. Whether an implementation leaks secret information
is a separate question. In Mid-Stream is evidence for the POLKA implementation path it studies; it does not show
that every exact check leaks the long-term key.

## Verdict (stop rule)
Closed for this candidate. The exact rule is equivalent in principle to NTRU's/POLKA's published checks; the cheaper
distance rule has no stated reason its disagreements with the ideal check (2025/299 Def. 10-11, Fig. 9: negligible
probability of an efficient adversary finding one, even with the ideal range-checking oracle) would be hard to find.
A parameter calculation would not touch that gap. Geometry and ciphertext validation are NOT ruled out as directions.

Reopening rule (Ng/Astra): return to computational agreement only with a specific cheaper predicate AND a mathematical
reason that finding a disagreement would solve a stated hard problem.
