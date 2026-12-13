# Focused check of IB-BP section 3.2 at tag `ibe-burn-review-r5` (hybrid ordering, G1 wording)

Brief: `puncture/burn/ibe/REVIEW_BRIEF_IBE_R5.md`. Tag `ibe-burn-review-r5`, commit 5fd07ff, used throughout
(detached checkout; nothing committed, pushed or tagged). This is a reading by an AI session with no prior
context on the proof. It is not a human cryptographic review and should not be cited as one.

## 0. Verdict

| Item | Verdict |
|---|---|
| Part 1 (own derivation) | Sampler first: n eps_samp + 16 L, and (16 rho_a^n L)^((a-1)/a). Guess first: 16 n eps_samp + 16 L, and 16 (rho_a^n L)^((a-1)/a). Same as the document's new and earlier forms. |
| 1. G2s and the product-law argument | Holds. Two presentation defects (D1, D2). |
| 2. G3[beta] defined on G2s | Holds. |
| 3. The two displays and the recomputed numbers | Holds. All numbers reproduced. |
| 4. Dependent figures in 3.3, 3.5, 3.11 | Holds. Every new figure is right and every earlier figure is labelled as earlier. Three stale phrases elsewhere (D3 to D5). |
| 5(a). Birthday term with the distinct-inputs wording | Holds after a stated addition (gap A1: one line on points already tested inside Dec; no term changes). |
| 5(b). Repeated pair in one Dec call, pre-challenge Dec, 4 q_D / 2^256 | Holds. One wording defect that predates the diff (D6). |
| 6. Anything weakened since r4 | Nothing found. |
| r4 record and R6 report (Part 1, H4, P1) | No disagreement on substance; two remarks (section 9). |

Errors: none found. Gaps: one (A1). Presentation defects: six (D1 to D6). No displayed term or number changes.

## 0.1 Order of work and disclosures

- 08:08:22 UTC, 2026-12-13: read `IBE_BURN.md` lines 64 to 187 only (section 2, section 3 preamble, 3.0, 3.1,
  3.2 up to the end of "Until Q the cases"), then `BURN_POOL.md` sections 2 and 3.
- 08:10:03 UTC: Part 1 written to a file (sha256 96e62fd3...4ff33b), reproduced unchanged in section 1 below.
  Only after that: the rest of 3.2, the diff, 3.3 / 3.5 / 3.11 passages, the R6 report.
- Deviations and hints, all disclosed:
  1. To find where to stop reading I ran a grep that printed the line numbers and the opening words (the ones
     the brief quotes) of the withheld paragraphs. No content of them was shown.
  2. The brief itself gives L, names the two remaining steps, the costs n eps_samp and rho_a^n, the factor 16
     and the exponent (a-1)/a, and lists the failure modes to consider. The permitted part of 3.2 names "G2s"
     and "E1 to E3" in one sentence, and 3.1 already states the conditional-independence argument for the
     n revealed pairs. My derivation was made with those hints; it is a check of a route, not a discovery.
  3. A directory listing showed the file names of the `REVIEW_*.md` files; I opened none before Part 1.
  4. Part 1 took about two minutes of wall-clock time. It is short because the argument is short.

## 1. Part 1, as written at 08:10:03 UTC (unchanged)

Written before reading the paragraphs "Order of the next two steps", "G2s", "G3[beta]", "Renyi form", the r4
record, any `REVIEW_*.md` file, or the diff. Read so far: the brief; `IBE_BURN.md` at 5fd07ff lines 64 to 187
(section 2, section 3 preamble, 3.0, 3.1, 3.2 up to the end of the paragraph "Until Q the cases");
`BURN_POOL.md` sections 2 and 3. Timestamp of writing: 2026-12-13 08:10:03 UTC.

Notation. n = N_slots - 4. P_{h,B} = law of one pair (Hid(i), Extract_B(Hid(i); rho).s2) (Hid(i) uniform, rho
fresh). F_h = law of (s1 + s2 h, s2), (s1, s2) <- D_{Z^2N, sigma}. Delta(h,B) = SD(P_{h,B}, F_h),
eps_samp = E[Delta]. R_a(P_{h,B} || F_h) <= rho_a for every admitted key (premise; Prest's R_a is the
(a-1)-th root form, multiplicative over independent coordinates, with probability preservation
P(E) <= (R_a(P||F) F(E))^((a-1)/a)). Given (not re-proved): Adv <= Pr[Q in G2] after the aborts; each S* key
is used at most once, one adaptive bit per use; with the S* keys unread and the other n pairs forward sampled,
Pr[Q] <= L. I read "L" as a bound on the probability of Q in the bit-guess game when the 4 guessed bits are
uniform (a reduction that draws beta itself); a bound for every fixed beta would imply it.

#### Common facts used by both orders
(F1) Structure of G2 as a function of the pairs. Fix (h, B, S*). B is erased at KeyGen; the oracles use only h,
the values t_i = Hid(i) and the stored s2_i. So the whole run, and the indicator of Q, is a function of the
N_slots pairs (t_i, s2_i) and of coins that are independent of them and have the same law whatever the pairs are
(adversary coins, m*, r, e1, e2_j, the other oracle tables, the challenge bit). Adaptivity of the adversary is
therefore inside one randomised map applied to the pairs and costs nothing (data processing).
(F2) Given (h, B), the N_slots pairs are independent and identically distributed (Hid values independent,
Extract stateless with fresh rho). S* is independent of (h, B) and of all pairs, so given (h, B, S*) the n pairs
outside S* are i.i.d. P_{h,B}, independent of the four S* pairs.
(F3) Bit guessing is a pointwise statement about one game that contains the S* keys. Index the four bits by
position j in S*. On one sample point omega of that game let beta0(omega) be the four bits the uses return
(0 for a key that is never used). Let Guess[beta] be the same game on the same omega, with the answer of the
use of S*_j replaced by beta_j. By induction over the oracle calls, Guess[beta0(omega)] and the original game
have the same transcript on omega, so 1[Q](omega) <= sum_beta 1[Q in Guess[beta]](omega) and
Pr[Q] <= sum_beta Pr[Q in Guess[beta]] = 16 Pr_{beta uniform}[Q in Guess[beta]]. This uses only "at most one use
per S* key" (a consequence of the erasure rule, not of the key law). In Guess[beta] no S* key value is read
(Corr comes after all four are erased), so the four S* pairs can be replaced by their first components alone.

#### Order A: sampler transfer first, then guess
Step A1 (transfer). Applied to G2 itself, the rule-based game with real KeyGen, all N_slots keys extracted with
B, S* keys present and used. Nobody has to run this game or the game after the transfer efficiently: both are
experiments run by a challenger who holds B. Define G2s: as G2, but for i outside S* draw (s1, s2) forward and
set Hid(i) = s1 + s2 h, s2_i = s2; the four S* pairs are still extracted with B. Space: the joint law of
(h, B, S*, all pairs, independent coins). Conditional on (h, B, S*), the two games differ only in the law of
the n outside pairs, P_{h,B}^n against F_h^n; the S* pairs have the same conditional law and are independent of
the others (F2), and everything else is the same map (F1).
- SD: |Pr[Q in G2 | h,B,S*] - Pr[Q in G2s | h,B,S*]| <= n Delta(h,B); average: Pr[Q in G2] <= Pr[Q in G2s] +
  n eps_samp.
- Renyi: R_a(P^n x rest || F^n x rest) <= rho_a^n for every (h, B, S*), so
  Pr[Q in G2 | h,B,S*] <= (rho_a^n Pr[Q in G2s | h,B,S*])^((a-1)/a); x -> x^((a-1)/a) is concave, so Jensen over
  (h, B, S*) gives Pr[Q in G2] <= (rho_a^n Pr[Q in G2s])^((a-1)/a). Direction: divergence of the real
  (extracted) law from the forward law, the event transferred from real to forward. "Every admitted key" is
  needed: an average bound on rho would not pass through this step in the same form.
Step A2 (guess), applied to G2s by (F3): Pr[Q in G2s] <= 16 Pr_beta[Q in G2s-Guess[beta]]. In that game the S*
keys are unread, the S* targets are uniform Hid values, the other n pairs are forward: B is not needed, and
this is the game L bounds. So Pr[Q in G2s] <= 16 L.
Result A:  SD     Pr[Q in G2] <= n eps_samp + 16 L
           Renyi  Pr[Q in G2] <= (16 rho_a^n L)^((a-1)/a) = 16^((a-1)/a) (rho_a^n L)^((a-1)/a).
What could go wrong and why it does not: (i) the bits depend on S* keys extracted with B, and the n real pairs
are correlated with them through B. Conditioning on (h, B) removes the correlation, and the S* pairs are common
to both sides, so they are part of the post-processing. (ii) G2s is a mixed game (four B-extracted keys beside
forward keys for the same h); no computational assumption is applied to it, only (F3), which is law-free.
(iii) Averaging over S*: it is independent of the pairs, and the pairs are i.i.d. over slots, so which n slots
are transferred does not matter. (iv) The factor 16 is applied after the transfer, so it multiplies L only; in
the Renyi form it sits under the exponent.

#### Order B: guess first, then sampler transfer
Step B1 (guess), applied to G2 by (F3): Pr[Q in G2] <= sum_beta Pr[Q in G2-Guess[beta]]. In G2-Guess[beta] the
S* keys are unread, so it is run with h, uniform S* targets and n pairs extracted with B.
Step B2 (transfer), applied to each G2-Guess[beta] (or to the uniform-beta game): space (h, B, S*, n pairs,
coins, beta).
- SD: Pr[Q in G2-Guess[beta]] <= Pr[Q in Guess[beta] forward] + n eps_samp for each beta, so
  Pr[Q in G2] <= 16 n eps_samp + 16 L. I see no way to avoid the 16 on the sampler term in this order: the
  alternative of transferring the event "Q and beta = beta0" in a uniform-beta game that keeps the S* keys gives
  Pr[Q in G2]/16 <= L + n eps_samp, the same thing.
- Renyi: Pr[Q in G2-Guess[beta]] <= (rho_a^n x_beta)^((a-1)/a) with x_beta the forward probability; summing with
  Jensen over the 16 values, Pr[Q in G2] <= 16 (rho_a^n L)^((a-1)/a).
Result B:  SD     Pr[Q in G2] <= 16 n eps_samp + 16 L
           Renyi  Pr[Q in G2] <= 16 (rho_a^n L)^((a-1)/a).
Nothing can go wrong with S* keys here (they are gone before the transfer); the price is the factor 16 on
n eps_samp, and 16 instead of 16^((a-1)/a) in the Renyi form.

#### Comparison and numbers (computed with Python decimal, 40 digits)
- Order A is at least as good in both versions. SD: sampler multiplier n against 16 n; for N_slots = 131,072,
  n = 131,068 against 2,097,088. Renyi: ratio B/A = 16^(1/a); a = 513: 16^(512/513) = 15.913759, ratio 1.005419.
- With L = 2^-128, a = 513, ln(rho_513^n) <= 1.278840598535e-3 (0.001844977 bits): order A gives
  (16 rho^n L)^(512/513) <= 2^-123.756443; order B gives 2^-123.748646.
- Full bound, order A: Adv <= 2 Pr[abort G1] + 2 Pr[abort G2] + n eps_samp + 16 L (SD), or with
  (16 rho_a^n L)^((a-1)/a) in place of the last two terms (Renyi). The 2 is because each abort hop moves each of
  the two case probabilities by at most Pr[abort].

## 2. Item 1: game G2s and the product-law argument. Holds.

Sentence by sentence (derived in Part 1 before reading, then compared):

| Sentence | Verdict | Note |
|---|---|---|
| G2s is run by a challenger who holds B; not a reduction | Holds | No computational assumption is applied to G2s; the next step is the law-free guessing. |
| The run is one fixed randomised function of (h, B), S*, the N_slots pairs, and further randomness | Holds | My (F1). See D1 for the list of further randomness. |
| B enters only through the pairs | Holds | B is erased at KeyGen; oracles read h, Hid(i), s2_i only. Extraction coins likewise. |
| Conditional on (h, B, S*) the N_slots pairs are independent in both games | Holds | Needs Hid independent over slots, Extract stateless with fresh coins, S* independent of the pairs: all stated. See D2 for the parenthesis. |
| The four S* pairs have the same law in both | Holds | Both are (uniform t, Extract_B(t).s2). |
| The n other pairs: real law in G2, forward law in G2s | Holds | These are exactly the two laws of Delta(h, B) and of rho_a. |
| Q is an event of those inputs | Holds | Q is determined by the inputs including the further randomness; the adversary's adaptivity is inside the map. |
| Transfer on the unconditional probability of Q | Holds | Nothing is conditioned on a transcript, an answer or a bit. The bits are part of the map. |
| SD line | Holds | Conditional distance of two products differing in n factors is at most n Delta(h, B); the average over (h, B) is n eps_samp. |
| Renyi line | Holds | Prest's form gives F(E) >= P(E)^(a/(a-1)) / R_a(P \|\| F), so P(E) <= (R_a F(E))^((a-1)/a) with P = G2 (real), F = G2s (forward): the direction is real from forward, as the premise is stated. R_a is 1 on common independent factors and at most rho_a on each of the n. For the randomised event, extend the space by the common independent coins. Jensen for the concave power, over (h, B, S*) with the same law in both games. It needs rho_a as a supremum over admitted keys, which is how it is defined. |

- D1 (presentation). The list "m*, r, e1, e2_j, the Hs, Hc and G tables, the adversary's coins" omits the
  uniform K of the "K random" case (and Hid at non-slot inputs, if the adversary may query them). Both are
  independent of the pairs with the same law in both games, so nothing changes; "among others" would do.
- D2 (presentation). "(Hid is uniform and independent on distinct slots, ...)" is literally true only in G2 and
  for the S* slots of G2s; in G2s the other Hid(i) are s1_i + s2_i h. The following clause "forward samples
  are independent" covers them, so the conclusion is right.

## 3. Item 2: G3[beta] defined on G2s. Holds.

- Pointwise argument: holds. It needs a game in which the S* keys exist (G2s has them, from Extract_B) and
  "at most one use per S* key". Indexing by order of use (text) or by slot position (my Part 1) both work;
  zero padding only over-counts.
- "Uses" and "until Q" do not depend on the law of the keys: holds. "Uses" rests on the erasure rule, Corr's
  timing and the rule-based Dec oracle. "Until Q" rests on G being a random oracle, the G2 abort rule (part of
  G2s, since G2s is "as G2") and Hc collision freedom. None mentions how Hid(i), s2_i were drawn.
- E1 = G3[beta] without B and without S* keys: holds. In G3[beta] the S* keys are drawn and never read, so
  dropping them leaves the law of the run unchanged; what remains is KeyGen's h, uniform Hid(S*_j), n forward
  pairs. Sim as written does this; its step (4) consumes a bit of beta exactly at a use (S* slot, alive, and a
  reference exists), which matches "the k-th use".
- Sum over 16 beta = 16 times the uniform-beta probability, bounded by L with one pair D1, D2': holds. D1 and
  D2 draw beta themselves, so each hop E1 -> E2 -> E3 is one advantage of one algorithm, and
  Pr[Q in E3] <= q_G / 2^256 holds for every beta. I did not re-derive E2, E3 or the unit factor (premise of
  the brief).

## 4. Item 3: the two displays. Holds.

- SD form = n eps_samp + 16 L + 2 Pr[abort G2] + 2 Pr[abort G1]:
  2 * ((q_c+q_D+1)^2 + (q_G+1)^2) / 2^257 = (...) / 2^256 and 2 * 4 q_D / 2^256 = 8 q_D / 2^256. The only
  change against r4 is the position of 16. Renyi form likewise, with [16 rho_a^n ( ... )]^((a-1)/a).
- Recomputed (Python decimal, 40 digits, and floats for the last line):

| Quantity | Document | Recomputed |
|---|---|---|
| Sampler multiplier at N_slots = 131,072 | 131,068, below 2^17 | 131,068 = 2^16.99996 |
| Earlier multiplier | 2,097,088 | 16 * 131,068 = 2,097,088 = 2^20.99996 |
| 16^(512/513) | 15.91376 | 15.9137588 |
| Gain over 16 outside the power | 0.0078 bits | 4/513 = 0.007797 bits |
| (16 * 2^-128 * rho^n)^(512/513), ln rho^n = 1.278840598535e-3 | 2^-123.75644 (3.11) | 2^-123.756443 |
| Same, earlier ordering | 2^-123.74865 | 2^-123.748646 |
| (1 - 1/q)^-1024 | 1.000122197... | 1.0001221971 |
| Last three lines at 2^64 queries of each kind | 2^-125.7 | 2^-125.678 (eps_u rows negligible) |

## 5. Item 4: dependent figures. Holds.

| Place | New figure | Check | Earlier figure, as labelled |
|---|---|---|---|
| 3.3 table row | 131,068 * Delta: 2^-46, 2^-18 | 2^-63 and 2^-35 times 2^16.99996: 2^-46.00004, 2^-18.00004 | 2,097,088 * Delta: 2^-42, 2^-14. Right. |
| 3.3 item 1 | "times 2^17" | right; 2^-26 * 2^17 = 2^-9, still "far too large" | 2^21. Right. |
| 3.3 conclusion, SD | 2^-18; multiplier 2^17 | right; 2^-20 * 2^17 = 2^-3, conclusion unchanged | 2^-14, 2^21. Right. |
| 3.3 conclusion, Renyi | (16 * 2^-128)^(512/513) = 2^-123.758 | -124 * 512/513 = -123.7583 | 16 * 2^-127.75 = 2^-123.750 (exactly -123.7505). Right. Relabelling E0, E1 as G2, G2s is right. |
| 3.5 route A | about 2^-103.3 | (16 * 2^-128)^(5/6) = 2^-103.33; the pool's ln R_6 is about 1.3e-11, invisible | 2^-102.67. Right. |
| 3.5 route B | 2^-93.4, 2^-100.8, not multiplied by 16 | 2^-121.4 * 2,048 * 131,068 = 2^-93.40; 2^-117.8 * 131,068 = 2^-100.80. The SD step is made on G2 (pinned code against rejecting variant, both run with B), so it is additive on Pr[Q in G2]: right. | 2^-89.4, 2^-96.8. Right. |
| 3.11, end of r1 record | 2^-123.75644 | reproduced | 2^-123.74865. Right. |

Remark, not a defect: with the factor 1.00128 the earlier value 2^-123.74865 was slightly above the rounded
"2^-123.75" used through 3.6 to 3.11; the new value 2^-123.75644 is below it, so "2^-123.75" is now a true
upper bound for that contribution.

Stale phrases the reordering left behind (presentation; none is used by a bound):
- D3. Section 4c, "Security argument" bullet: "E0 to E3 build Body with Compress only". There is no E0 now.
- D4. r4 record, the ADOPTED bullet: "The displayed forms are valid and weaker" now reads as if it were about
  the current displays. It is about the displays at r4.
- D5. Status paragraph at the top: it says the outer theorem had one reader at r4 and that "both displayed
  bounds hold". The displays have changed since; the sentence should say the r4 displays were read and the
  reordered ones were added afterwards.

## 6. Item 5: G1 wording

(a) Birthday term. Holds after a stated addition.
- Hc: at most q_c + q_D + 1 evaluations (adversary, one per Dec, the challenge; Punc calls none), so
  (q_c+q_D+1)^2 / 2^257. Holds.
- Tag collisions: the distinct-inputs wording is necessary (as worded at r4 a repeated query was a
  "collision" with probability 1) and sufficient for its use: after G1 a (dc, tag) has at most one message in
  the adversary's list, and no adversary entry (m', dc*) has tag part tag*.
- Gap A1. The count (q_G+1)^2 / 2^257 treats each of the q_G + 1 points as carrying a fresh uniform tag when
  queried. In the real game, where G1's events are measured, a point may already have been evaluated inside a
  Dec call and compared with that call's tag T without matching; the adversary then knows tag != T, and the
  tag is uniform on 2^256 - 1 values, not 2^256. (A point is tested against at most one T: a later Dec with
  the same dc has the same body, so its slots are gone.) Each pair of distinct points then collides with
  probability at most 1 / (2^256 - 1), and C(n, 2) / (2^256 - 1) <= n^2 / 2^257 for every n <= 2^256, so the
  displayed term is valid as it stands. One sentence to that effect closes it. The text should also say that
  "G queries" in this event means the adversary's queries and the challenger's one, not evaluations inside
  Dec (the count q_G + 1 implies it).

(b) Same pair at two slots of one Dec call; pre-challenge Dec. Holds.
- Two slots of one call decoding to the same unqueried m_j: the first test samples G(m_j, dc) and fails (or
  the event has occurred); the second compares the same value with the same tag and fails with certainty.
  So a call pays 2^-256 once per distinct unqueried pair, at most 4.
- Pre-challenge Dec: the challenger's entry does not exist, an earlier Dec with the same dc erased the slots,
  so every unqueried decoded pair is unsampled when first tested, including when the body later turns out to
  be the challenge body (that case then matters for "until Q" and is removed by the G2 abort, not by G1).
- Third event with dc = dc*: m_j = m* cannot match (tag != tag*); m_j != m* and unqueried is unsampled, since
  any earlier Dec with that body, before or after the challenge, erased S*. Fourth event: only the first
  Dec(C*) reaches a key, at most 4 distinct pairs.
- Every Dec call is of one kind or the other and pays at most 4 * 2^-256, so 4 q_D / 2^256 covers the third
  and fourth events together, with q_D counting Dec(C*).
- D6 (presentation, already present at r4). "the adversary never queried to G" should be "had not queried to
  G when the Dec call is made". The rule-based oracle reads the adversary's list at the time of the call, so
  the abort event must be the at-the-time one. The 2^-256 argument is made for that event, so the bound covers
  it.

## 7. Item 6: anything weakened since r4

Nothing found. I read the whole diff of `IBE_BURN.md`. The additions to 3.2 other than the two changes (the
conventions paragraph, the Dec(C*) clause, the rule-based oracle, the law of S*, the reworded "until Q", Sim,
D1, D2, uniform beta) add hypotheses or detail and remove none. The Corr convention "as soon as all four S*
slots are erased" admits more adversaries than the literal one, and the proof uses only that no S* key
survives. The r4 Renyi statement about E0 and E1 is replaced by the stronger G2 / G2s one.

## 8. Section 4b(b), minimum-distance sentence (optional in the brief)

Checked by hand and by running `fail/mindist_check.py`; its output is identical to `fail/mindist_check.txt`.
The distance to Encode(1) is (q+1)/2 - y for 1 <= w <= (q-1)/2 and (q-1)/2 - y for w >= (q+1)/2 or w = 0, so
the sum of distances to Encode(1) is 2(q+1) - (k+z) - sum y and the rule outputs 1 iff
sum y > q + 1 - (k+z)/2, ties going to 0. The example 0, 2793472, 2793473, 2793473 gives 8,380,418 and
8,380,417 as stated.

## 9. The r4 record in 3.2 and the R6 report (Part 1, H4, P1), read last

No disagreement on substance.
- R6's P1 and the parenthesis of its H4 are my order A; its H3 then H4 is my order B. Same bounds in both
  versions.
- Remark 1. R6's Part 1 sketch runs guess first (H3, then H4) and gives sampler-first only in a parenthesis,
  while its displayed theorem and the "Mine (Part 1)" column of its section 5 are the sampler-first forms. The
  r4 record's "the reader proposed" is accurate; "derived in Part 1, H4" in P1 means that parenthesis.
- Remark 2. For the average over keys R6 uses "R_a^(a-1) of the joint laws is the average of the conditional
  values", the document and I use Jensen on the conditional inequality. Both are valid and give the same line.
- R6's G1 table accepts the tag-collision row as worded at r4 and does not mention the repeated query or the
  conditioning of gap A1. Its H1(ii) is worded "not queried before", the wording D6 asks for.
- The r4 record's figures (2^17.0 against 2^21.0, 0.008 bits) agree with section 4 above.

## 10. What I derived, what I only read, what I did not check

- Derived myself: Part 1 (both orders, both versions); every row of item 1; the pointwise argument on G2s;
  the abort factor 2; every number in sections 4 and 5; the case analysis of G1's third and fourth events
  and gap A1; the minimum-distance formula.
- Only read: E2, E3, the unit factor and the bound L (given by the brief); eps_u; the "until Q" paragraph;
  Sim, D1, D2 (read for consistency with G3[beta], not re-proved); the base figures of 3.5 (2^-121.4,
  2^-117.8, ln R_6) and of 3.3 (eps = 2^-64, 2^-36; ln rho_513^n), taken from the document's tables.
- Not checked: the sampler premise and any value of eps_samp or rho_a; 3.3 to 3.11 beyond the named figures;
  sections 4 onwards except the one sentence of 4b(b); the hardness assumptions; parameter choices; any code
  other than running `fail/mindist_check.py`; `REVIEW_*.md` files other than the named parts of R6.
