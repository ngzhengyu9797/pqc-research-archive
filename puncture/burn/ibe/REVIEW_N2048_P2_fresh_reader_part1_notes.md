# Part 1 notes (written before opening PILOT2_N2048.md, PILOT_N2048.md s.9, IBE_BURN.md 4g, any p2_*.json, p2_logs, fail_2048_k.json, REVIEW_*.md)

Opened so far: the seven code files named in the brief plus extract_bench.py, extract_e1.py (setup, keygen_certified),
ref_compare.getkey, grep of tree_cert.py / centre_cert.py for `seed`, `raise`, `assert`; falcon.py ntrugen.py;
IBE_BURN.md lines 1499-1761 (4b, 4c).  The docstring of fail_2048_k.py and the comment in pilot_budget.py were read with the
code (they state that P1 used a fourth power; that is the only "expected conclusion" I saw before deriving item 1).

## 1. Four slots, shared (r, e1)
Slot j: v_j - s2_j u = Encode(m) + X_j + e2_j + delta_v,  X_j = r s1_j - e1 s2_j over Z (du lossless, so no delta_u).
Coefficient i of X_j is <s_j, w_i>, w_i a signed permutation of (r, e1): |w_i|_2^2 = V := |r|^2 + |e1|^2 for every i.
Forward law: s_j has independent centred D_{Z,sigma} coordinates, E exp(t s) <= exp(t^2 sigma^2 / 2), independent
of (r, e1) and of the other slots' keys.
rep 1: wrong bit => |X_i| > T = B1 - 2 - Dv for one of 256 i.  Given (r, e1):
    P(slot fails | r, e1) <= g(V) := min(1, 512 exp(-T^2 / (2 sigma^2 V))).
rep 2: wrong bit => |n_0| + |n_1| >= need2 => |X_i| + |X_(i+N/2)| >= T = need2 - 2 (2 + Dv) => |<s, w_i +- w_(i+N/2)>| >= T.
    w_(i+N/2) = J w_i, J = multiplication by x^(N/2): <a, x^(N/2) a> = coefficient N/2 of a a* = 0 (a a* is self-adjoint,
    c_(N/2) = -c_(N/2)).  So |w_i +- J w_i|^2 = 2V and g(V) = min(1, 1024 exp(-T^2 / (4 sigma^2 V))).
Given (r, e1) the four failure events are functions of independent keys (and of independent e2_j, which the bound
dominates pointwise), hence independent:
    P(all four fail) = E[ prod_j P(fail_j | r, e1) ] <= E_V[ g(V)^4 ].
Fourth power of the averaged bound: (E g)^4 <= E g^4 (Jensen), strictly unless g(V) is a.s. constant.  So (E g)^4 is
NOT implied; it is smaller than the valid bound.  It is not a valid derivation.  (Whether the true probability is below
it is unknown; the events are positively correlated through V.)
Single-lambda form: g <= C e^(-lam T) e^(lam^2 s2 V / 2), s2 = rep sigma^2, so
    E g^4 <= C^4 e^(-4 lam T) M(2 s2 lam^2)^(2N),  M(t) = (6 + 8 e^t + 2 e^(4t)) / 16.
Second bound (4c(b) with n = 2N = 4096): P(<s, a> > T) <= e^J P(<Y, a> > T - |a|_1/2), J = 2N / (24 sigma^2),
then Q(x) <= phi(x)/x.  Shift used:
    rep 1: a = w_i, |a|_1 = |r|_1 + |e1|_1 <= 2 * 2N = 8192, shift |a|_1/2 <= 2N = 4096.
    rep 2: a = w_i +- J w_i, entries in [-4, 4], |a|_1 <= 2 |w|_1 <= 16384, shift <= 4N = 8192.  The bound 4N is attained
           (r, e1 all +-2 with r_i = +- r_(i+N/2)), so T - 2N is NOT a valid worst-case shift for rep 2.
    V-dependent alternative (valid for every (r, e1) because the Mills expression is increasing in the shift):
           rep 1: |a|_1 <= min(V, sqrt(2N V), 4N);  rep 2: |a|_1 <= min(2 |w|_1, sqrt(2N * 2V), 2V).
Numbers (bounds.py -> bounds.json; float64 law of V by convolution, mpmath for the one-lambda Chernoff; not interval
arithmetic).  Thresholds from fail_2048.checks: T = 3,142,653 / 3,666,429 / 3,142,652.  log2 of the forward bound:

| config | k | Chernoff, one lambda | Chernoff per V, exact V | Mills, worst-case shift | Mills, V-dependent shift | (one-slot)^4, NOT a bound (Chernoff / Mills wc) |
|---|---|---|---|---|---|---|
| 1 | 1 | -35.7229 | -35.7389 | -39.9200 | -39.9787 | |
| 1 | 4 | -140.0587 | -140.1176 | -156.7661 | -156.9895 | -142.89 / -159.68 |
| 2 | 1 | -51.7518 | -51.7733 | -56.1555 | -56.2232 | |
| 2 | 4 | -201.9041 | -201.9815 | -219.4130 | -219.6671 | -207.01 / -224.62 |
| 3 | 1 | -34.7229 | -34.7389 | -38.8024 (4N) | -38.9540 | |
| 3 | 4 | -136.0586 | -136.1175 | -152.3098 (4N) | -152.8927 | -138.89 / -155.21 |

Config 3 with the unjustified shift 2N: -38.9200 (k = 1), -152.7660 (k = 4).  It is 0.46 bits stronger than the valid
worst-case figure at k = 4, and weaker than the V-dependent figure.
Not included above: the Renyi transfer (needs the 3.7 certificate, out of scope).

## 2. Uniqueness of the exact Babai step
Claim: with f invertible mod q, the output of one exact step at degree N is the same for every solution (F, G).
Proof.  R = Z[x]/(x^N + 1), K its fraction field.  Let (F, G), (F', G') solve f G - g F = q; dF = F' - F, dG = G' - G,
f dG = g dF.  f != 0 in K (it is a unit mod q), c := dF / f in K, and dG = c g.  The ideal I = (f, g) contains q;
f is a unit mod q so I + qR = R; qR is inside I so I = R: there are a, b in R with a f + b g = 1, and
c = c a f + c b g = a dF + b dG is in R.  So (F', G') = (F, G) + c (f, g), c in R.
Projection: P(F, G) = (F f* + G g*) / (f f* + g g*) in K; P(F', G') = P(F, G) + c with c integral.  D = f f* + g g* has
all embeddings > 0, so det = N(D)/gcd > 0 and num/det = A adj / det = A / D exactly.
Rounding: _rdiv(a, d) = floor((2a + d) / (2d)); _rdiv(a + c d, d) = _rdiv(a, d) + c exactly.  So k' = k + c and
(F', G') - k' (f, g) = (F, G) - k (f, g).  QED.  The output is the unique solution whose projection lies in [-1/2, 1/2)^N.
Without invertibility it can fail: I may be a proper divisor of (q) and c need not be integral.
Consequences: the top-degree (F, G) is a function of (f, g) alone.  It does not depend on the lower-degree reductions
(they change sizes and time only), nor on the multiplication routine, provided the arithmetic is exact.
Code: adjdet: D(x) D(-x) is even (x -> -x fixes x^n + 1), = E(x^2); recursion gives E a = det', so D * (D(-x) a(x^2)) = det'.
Content removal keeps D adj = det and makes det > 0 only if the sign rule is right: c takes the sign of det, so det//c > 0. OK.
projection asserts D adj = det and det > 0 on every call.  Degree 4 closed form: D = D* forces d2 = 0, d3 = -d1;
D D(-x) = d0^2 - d1^2 (x - x^3)^2 = d0^2 - 2 d1^2. OK.  The re-check in n2048_p2 recomputes num/det of the OUTPUT and asserts
-det <= 2 num < det.  In exact arithmetic it cannot fail (new num = old num - k det), so it tests the arithmetic
(karamul, big ints), not a mathematical condition.  It does not re-check f G - g F = q (p2_solver does, at the top degree only;
tree_cert C0 does for keys reaching setup).
Karatsuba: karamul is exact integer arithmetic on Python ints, as is the schoolbook _nmul, so no result changes.
Checked: uniq_test.py, degrees 2..64, 119 keys, 6 shifts c up to 10^15, both multipliers: one output each; no tie seen.

## 3. Law of admitted keys
keygen_bounded under n2048_p2: proposals (f, g) = rint of 2N iid binary64 normals, sd 1.17 sqrt(q / 2N), from the
numpy Generator; accepted iff, in this order,
  (i) ntrugen.gs_norm(f, g, q) <= 1.17^2 q  -- evaluated in BINARY64 FFT arithmetic (falcon.py mul/div/adj; the 2,048
      roots are cmath.sqrt of falcon.py's 1,024 table);
  (ii) f invertible mod q; (iii) g invertible mod q (exact, int64);
  (iv) ntru_solve returns: only ValueError("gcd") at degree 1, i.e. gcd(N(f), N(g)) != 1, can refuse; ReduceLimit is
      unreachable because every degree is in EXACT_DEGREES.
The output (F, G) is the function of (f, g) of item 2.  So the law of keygen_bounded's output is
  the proposal law conditioned on A(f, g) = {gs_norm_float <= 1.3689 q, f, g units mod q, gcd(Res f, Res g) = 1}.
(i) is exact-rational-valued in principle but is decided in floating point, so A depends on the platform's binary64
FFT/libm (cmath.sqrt, numpy normal -> rint) for proposals within rounding distance of the threshold; (ii)-(iv) are exact.
p2_setup.py fresh: X <- keygen_bounded; output X iff e1.setup(X) returns; otherwise the next X from the same rng.
Law = proposal law | A(f, g) and S(f, g), S = "C0-C3 hold as evaluated by tree_cert.run / centre_cert.certify on this
platform" (interval / mpmath / binary64 code; S is a function of (f, g, F, G) = of (f, g)).  `seed` passed to setup is a label.
Still depends on, besides (f, g): the platform (binary64 gs_norm, the certificate programs' numerics, numpy's normal
stream), the falcon.py revision, and nothing else: no pass limit, no solver history.
Exceptions.  Redraw: 'norm', 'f not invertible', 'g not invertible', ValueError from ntru_solve ('gcd'; ReduceLimit is a
ValueError subclass caught first and cannot occur); in p2_setup.try_setup ValueError (key not certified) AND AssertionError
(any assert inside setup, tree_cert, centre_cert) -> candidate recorded as refused, fresh X drawn.
Abort: AssertionError inside keygen_bounded (projection: D adj = det, det > 0, degree 2/4 shape; the residual re-check),
any other exception anywhere (e.g. OverflowError, ZeroDivisionError, MemoryError), and everything in regress mode.
Remark: treating AssertionError in setup as a refusal makes "an internal self-check failed" part of the acceptance
event S; extract_e1.keygen_certified (the specified generator) catches ValueError only.  These differ if an assert ever fires.

## 5. Decryption test in p2_setup.py (read, not run yet)
- one (rr, e_1, m) and one u per body; S = 4 distinct identities from SHAKE-256(u, SHA3-256(h)); the loop over S reuses
  rr, ud; e_2 fresh per slot.  Shared (r, e1), shared u: yes.
- slot i is encrypted to pts[i] = Hid(i) and decrypted with keys[i] = the s2 extracted for identity i: separate key per slot: yes.
  s1 + s2 h = Hid(i) mod q is accumulated into `ok` and reported, not asserted before decrypting.
- w = Decompress(v) - s2 u = Encode(m) + r s1 - e1 s2 + e2 + delta_v: correct with h = g/f (asserted f h = g).
- Compress = floor((2^d x + floor(q/2)) / q) mod 2^d, Decompress = floor((q z + 2^(d-1)) / 2^d): the formulas of fail_2048.checks.
  du = bit length of q; `assert (ud == y).all()` checks losslessness on every body.
- rep 2: positions b and b + N/2 (pos = [0..255] ++ [1024..1279]); tile(m, 2); decoder
  min(w, q - w) summed over the two positions >= (q - 1)/2 -> 1: the rule fail_2048.checks analyses (THR2).
- rep 1 decoder ((w + floor(q/4)) mod q) div ((q+1)/2): as in checks.
- negmul ranges: |s2| must stay below 2^17 (comment in extract_bench); at sigma = 6219 that is 21 sigma. Fine.
Defects (presentation / robustness only): "worst_noise_over_q4" for rep 2 is the largest single-coefficient noise over q/4,
not the quantity the rep-2 decoder thresholds (sum of two against (q-1)/2); slots() loops forever or misbehaves if nid < 4
or the 64 candidates are exhausted; sender coins use default_rng([abs(seed), 8]), so the direct and F1 keys of seed 101
get the same (r, e1, m, e2) stream; extraction uses os.urandom, so the figures are not reproducible to the digit; the
test says nothing about the tail (stated in the code comment).

## 4. Runs (falcon.py 5145a81, numpy/mpmath from pip, 8-core VM; five solver runs and seven setup runs ran concurrently, CPU times are process_time)
p2_solver.py (--p1 on all):

| seed, stream, q | admitted proposal | reasons | f G - g F = q exact | max residual, top degree / all degrees | max abs F, G | P2 solver CPU s | P1 solver CPU s | P1 result |
|---|---|---|---|---|---|---|---|---|
| 101 direct, 16,760,833 | 12 | 11 norm | true | 0.499896 / 0.499896 | 3193, 3016 | 11.50 | 81.50 | same (F, G); 483 passes at degree 1024 |
| 101 F1, 16,760,833 | 11 | 10 norm | true | 0.499863 / 0.499935 | 3250, 3560 | 11.41 | 79.83 | same (F, G); 483 passes at 1024 |
| 2026121409 direct, 16,760,833 | 43 | 42 norm | true | 0.499842 / 0.499849 | 3414, 3095 | 12.27 | 1.46 (refused) | ReduceLimit at degree 8 (366 passes, gap 5792) |
| 2026121491 direct, 16,760,833 | 123 | 119 norm, 3 gcd | true | 0.499965 / 0.499965 | 3387, 3016 | 13.54 | 72.40 | same (F, G); 484 passes at 1024 |
| 2026121304 F1, 8,380,417 | 101 | 100 norm | true | 0.499914 / 0.499914 | 2491, 2310 | 12.27 | 70.58 | same (F, G); 459 passes at 1024, 13 at 512 |

11 exact steps per solve; every residual in [-1/2, 1/2) (asserted by the code, values above are the recomputed maxima).
P1 / P2 CPU ratio on the four keys where P1 returns: 7.1, 7.0, 5.3, 5.8.  On 2026121409 P1 does not return, so there is no pair.
p2_setup.py (12 identities, 24 bodies, TAG=_review so no archived file was overwritten):

| mode, seed, q | candidates / proposals | refusals | C0-C3 | width relerr log2, centre bound log2 | decryption test |
|---|---|---|---|---|---|
| regress 2026121491, 16,760,833 | key of proposal 123 | - | all true | -42.46, -23.89 | config 1 and 2: 24 bodies, 96 slot decodes, 0 bit errors |
| regress 101, 16,760,833 | proposal 12 | - | all true | -44.42, -25.63 | config 1, 2: 0 errors |
| regress 2026121409, 16,760,833 | proposal 43 | - | all true | -43.52, -24.97 | config 1, 2: 0 errors |
| regress -2026121304, 8,380,417 | proposal 101 | - | all true | -44.36, -26.42 | config 3: 24 bodies, 96 decodes, 0 errors |
| fresh 777000111, 16,760,833 | 1 / 100 | 99 norm; no setup refusal | all true | -43.75, -24.68 | config 1, 2: 0 errors |
| fresh 314159265, 16,760,833 | 1 / 29 | 27 norm, 1 gcd; no setup refusal | all true | -43.87, -26.11 | config 1, 2: 0 errors |
| fresh 777000222, 8,380,417 | 1 / 29 | 27 norm, 1 gcd; no setup refusal | all true | -44.71, -25.59 | config 3: 0 errors |

Preimage relation in exact integers: true on all 84 extractions.  Largest single-coefficient noise over q/4: 0.54-0.59 (config 1),
0.43-0.48 (config 2), 0.72-0.73 (config 3, per coefficient).  Finite runs; nothing about the tail.
