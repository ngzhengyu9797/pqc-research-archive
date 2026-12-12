# Independent reading of the outer burn-pool theorem of IB-BP (IBE_BURN.md section 3.2)

Revision: tag `ibe-burn-review-r4` = commit `94aca1de523d97571389cd95d61ba81dfa8b92c2` of
`ngzhengyu9797/pqc-research-archive`. Reviewer: an AI session with no prior sight of this work. This is not a
human cryptographic review. Nothing was pushed, no PR was opened, the tag was not moved.

## 0. Verdict

**The claim holds after stated corrections. Neither displayed bound changes.** Both the SD form and the Renyi
form are valid for every classical-ROM adversary in the game of section 3.2, given premises (i) and (ii),
provided q_D counts the query Dec(C*). I found no attack inside the game and no wrong inequality. The
corrections are to the proof text, not to the numbers:

1. G1's third abort event excludes Dec(C*), but the later "bit = slot decodes to m*" needs it for Dec(C*) too
   (finding E1). The displayed 4 q_D / 2^256 already pays for it.
2. D1 and D2 are not written as algorithms. They exist and can answer every oracle; section 3 below writes
   them out. Three things the text leaves unsaid are needed for that (findings G1 to G3).
3. One sentence about tag* is false as worded and true after rewording (finding E2).

Both forms are looser than necessary by the placement of the factor 16 (finding P1); that is not an error.

The theorem does not use honest correctness anywhere (section 2.7).

## 0.1 Order of work and disclosures

- Part 1 was written and frozen (timestamp and SHA-256 below) before I read `BURN_POOL.md` sections 4 to 5,
  `IBE_BURN.md` from "G1." onwards, the preamble of section 3, section 3.0, `BURN_POOL_REVIEW.md` or any
  `REVIEW_*.md`. Part 1 below is that file unchanged.
- Part 1 is not blind to the shape of the proof: the brief itself names G1 to G3, the factor 16, eps_u, E0 to
  E3, D1, D2 and the Renyi step. My Part 1 route should be read as "derived with those hints".
- Before Part 1 I also saw: the heading lists of both documents, the directory listing, and my memory notes
  on the repository (three lines, none about this proof).
- The displayed bound and the 256-bit lengths of Hc and the tag are outside the text permitted for Part 1, so
  Part 1 keeps those lengths symbolic.
- During Part 2 I opened a few lines of section 4 (parameter table) and 4c(c) (Compress bins, the eps_u
  column and the "security argument" bullet) to confirm what Compress is. Sections 3.3 to 3.11 were not read.
- Reviews were read last. `REVIEW_BRIEF_IBE_R4.md` was not opened (I assume it is the brief I was given).

Frozen Part 1: `2026-12-12 00:02:15 UTC`, SHA-256 `83d8514b659496720ef86d4bbd795c26ae4dd7e206825ff4d063603a79990936`.

---

## Part 1: own analysis (written before reading the proof)

Read for this part, at tag `ibe-burn-review-r4` (commit 94aca1d): `IBE_BURN.md` section 2, section 3.1, and
lines 123 to 126 of section 3.2 (the game paragraph, which ends before "G1."); `BURN_POOL.md` sections 2 and 3.
Also seen: the heading lists of both files and the file listing of `puncture/burn/` (names only). Not read at
this point: `BURN_POOL.md` sections 4 and 5, `BURN_POOL_REVIEW.md`, `IBE_BURN.md` from "G1." onwards, any
`REVIEW_*.md` or `REVIEW_BRIEF_*.md` file. One consequence: the displayed bound sits after "G1." in the
file, so Part 1 was written without seeing the bound or the names of its terms.

### 1.1 The game as I read it

Setup. (h, B) <- KeyGen, h a unit. For every i in [N_slots]: t_i = Hid(i), (s1_i, s2_i) <- Extract_B(t_i) with
s1_i + s2_i h = t_i. B and all s1_i are erased. State: st[i] = s2_i or ERASED. The adversary A gets h and
classical access to Hid, Hs, Hc, G (and H, a public hash; H(h) is one fixed string in this single-key game).

Notation for a string C = (u, v_1..v_4, tag): S(C) = Hs(u, H(h)) (four distinct slots, depends on u only),
dc(C) = Hc(u, v_1..v_4, H(h)) (depends on everything except tag).

- Dec(C), C != C*: for j = 1..4 in order, if st[S_j] != ERASED: m_j = Decode(v_j - trunc(u st[S_j])),
  (K_j, tag_j) = G(m_j, dc); if tag_j = tag remember K_j and stop. Then set st[S_1..S_4] = ERASED. Return the
  remembered K_j, or REJECT.
- Dec(C*) (after the challenge): same procedure and same erasure, but returns only accept/reject and the index
  j of the matching slot.
- Punc(C): st[S_1..S_4] = ERASED. Returns nothing.
- Challenge, once: (C*, K_1) <- Enc(h), K_0 uniform, b uniform; return (C*, K_b). S* = S(C*).
- Corr: returns all surviving st[i]. Refused before the challenge and until C* is punctured.
- A outputs a bit; Adv = |Pr[A = 1 | b = 1] - Pr[A = 1 | b = 0]|.

Points the permitted text leaves open, and the reading I chose:

| # | Open point | Reading chosen |
|---|---|---|
| a | "C* has been punctured": literally "Punc(C*) or Dec(C*) was called", or "all four S* slots are erased" (which also happens after Dec/Punc of any other string with u = u*, or after four separate queries that each hit one S* slot) | Corr is allowed as soon as all four S* slots are erased. This gives A more; the literal reading is a special case. |
| b | Whether Dec on C != C* returns the matching slot index (BP section 2 returns only K_j or REJECT) | K_j or REJECT only. I also checked the stronger variant that returns the index: nothing in 1.3 changes. Timing (how many slots were tried) is outside the game. |
| c | Lengths of tag, dc and K are not given in section 2 | Symbolic: tau = tag bits, lambda_c = dc bits. The bound must contain them. |
| d | H is not listed among the random oracles | A fixed public function; only the constant H(h) matters; no collision term can arise with one key. |
| e | Law of Hs output | Uniform over ordered 4-tuples of distinct slots, independent per input. |
| f | "e2_j <- chi" (dimension) | chi^(256 rep), i.e. the truncation of a chi^N vector, so that v_j = Compress(trunc(r Hid(S_j) + e_j) + Encode(m)). |
| g | Dec applies to u as received | u is used decompressed, without range or re-encryption checks; any string of the right length is a valid query. |
| h | Dec(C*) when no surviving slot matches | Returns "reject" with no index. A second Dec(C*) finds four erased slots and rejects. |
| i | Punc and Dec before the challenge on slots the challenge will later use | Allowed; the challenge is produced by Enc regardless of which slots survive. |
| j | Whether KeyGen's extraction can fail or retry | Taken from the premise: Extract_B is stateless with fresh randomness per call. |
| k | Hid takes the slot index only, not h | As written. Irrelevant for one key; it matters for any multi-key statement (not claimed). |
| l | Number of Corr calls | Any number after the condition holds. |

### 1.2 Attacks tried

Throughout, "use of key i" means one execution of the line m_j = Decode(v_j - trunc(u s2_i)), tag test included.
Structural fact, checked against Dec and Punc: a slot is erased at the end of the first Dec or Punc whose slot
set contains it, so every key is used at most once in the whole game, by one query, at one position.

| Avenue | What it yields | Cost / why it stops |
|---|---|---|
| (u*, v' != v*, tag'), any v' including v*_j + Encode(delta), swapped v*_j, or constants | Same slots S*, new dc'. Slot j accepts only if tag' = tag part of G(m_j, dc') where m_j is m* xor delta or a value with about 256 bits of entropy for A. A cannot evaluate G(m_j, dc') without m_j. Answer: REJECT except with probability 4 x 2^-tau, or after A has already queried G at m*-dependent points (which is the event Q below). All four S* keys are then erased, so this can be done once. | One query; yields at most one adaptive predicate per S* key ("does slot j decode to my guess"), i.e. the classical reaction attack limited to one bit per key. |
| (u*, v*, tag' != tag*): same body, other tag | dc' = dc*. Every slot that decodes to m* computes tag* != tag' and rejects with certainty; a slot that mis-decodes to m' accepts only if G(m', dc*) has tag part tag'. K* is never returned. | Burns S*. No information beyond the bits above. This is the reason dc must not cover tag and Dec(C*) must not return K: both are respected. |
| Another u' with S(u') meeting S* (found by grinding Hs after the challenge, about N_slots/4 Hs calls per hit, or by accident before it) | A chooses u', v', tag' freely, so it gets one bit of a chosen predicate of s2_i for an S* key: "Decode(v' - trunc(u' s2_i)) = m_guess", for example a threshold test on a coefficient of s2_i with u' a constant. The key is then erased. The three other slots of the query are non-S* keys that Corr returns anyway. | At most four such bits in total over the whole game, shared with the Dec(C*) answer (a key used here is no longer available to Dec(C*)). Costs the receiver the slot (availability). |
| Replay of C* or of any query | Second run finds erased slots: REJECT. | Nothing. |
| Queries before the challenge addressing future S* slots | S* is a fresh Hs value at a point u* that A cannot predict, so pre-challenge queries hit S* slots only by chance (about 16 q/N_slots, not negligible). Each hit reveals one bit about that key and erases it. A can also erase the whole pool before the challenge. | Still at most one use per S* key. A proof must answer these queries without the S* keys; it cannot assume no hit. Predicting u* itself would need the max-probability of u* (a term in the bound). |
| Accept/reject and slot index of Dec(C*) | First j among surviving S* slots with tag_j = tag*. Depends on decoding noise at each slot, i.e. on (r, e1, e2_j, s1, s2). | At most log2(5) bits, a function of the per-key bits. Does not involve K. If decoding is incorrect at a slot, the index reveals that; correctness is not needed for secrecy. |
| Order of slots | Only through "first match"; keys after the first match are erased unused. | Nothing more. |
| Puncture timing | Punc(C*) before Dec(C*): keys gone, Corr allowed, no S* key ever used. Partial puncture through other u': covered above. | Nothing. |
| Corruption timing | After all S* slots are erased, Corr gives up to N_slots - 4 pairs (Hid(i), s2_i), hence s1_i. This is the GPV leakage about B: exactly the sampler premise. Pre-challenge keys used in Dec answers are functions of the same pairs. | Premise (i). Corr before puncture is excluded by the game and would be a total break. |
| Hc: second body with dc = dc* | If found, (u', v', tag*) with a slot decoding to m* returns K*. | Needs a target collision on Hc: (q_c + q_D) 2^-lambda_c. Must be in the bound. |
| G: tag collisions | Two messages with the same (dc, tag) make an accept ambiguous for a simulator; a G(m', dc*) with tag part tag* changes the Dec(C*) index. | q_G^2 2^-tau and q_G 2^-tau. Tag length therefore enters the bound quadratically in q_G. |
| G: guessing m* | Query G(m*, dc*): K* known. | q_G 2^-256 once the body hides m*. |
| Hs: predicting u* to pre-burn or to fix S* | Needs Pr[u* = u] for an adaptively chosen u given h. | Counts every Hs evaluation made before the challenge, including those inside Dec and Punc. |
| Hid | Hid(i) is public and uniform; the only use is as IBE identities. | No query-count term should be needed. |
| K_b itself | No oracle takes K as input. | Nothing. |

I found no adversary that does better than: four chosen one-bit predicates on the S* keys, plus the generic
terms. None of the avenues yields information on K* without either the event "A queries G(m*, dc*)" or an Hc
collision with dc*.

### 1.3 The theorem I believe, and its proof sketch

Let n = N_slots - 4, c = (a - 1)/a, R_a = the order-a Renyi divergence bound of premise (i) for one pair
(in the multiplicative convention, so that Pr_P[E] <= (Pr_Q[E] R_a)^c). Then for every classical-ROM
adversary A there are explicit D1, D2 with about the running time of A such that

    Adv(A) <= T_abort + 16^c ( R_a^n ( Adv_dNTRU^x(D1) + Adv_RLWE^x(D2) + q_G 2^-256 ) )^c ,

    T_abort = O( (q_G + 1)^2 2^-tau + 4 (q_D + 1) 2^-tau + (q_c + q_D + 1) 2^-lambda_c
                 + (q_s + q_D + q_P) eps_u ),

where eps_u = E_h[ max_u Pr_{r,e1}[ Compress(r h + e1, du) = u ] ]. With 16 in place of 16^c and a factor 2 on
T_abort the statement is weaker and equally acceptable. Statistical-distance form:

    Adv(A) <= T_abort + n eps_samp + 16 ( Adv_dNTRU^x(D1) + Adv_RLWE^x(D2) + q_G 2^-256 ).

Sketch.

H0 = real game. Q = "A queries G(m*, dc*)". The b = 1 and b = 0 games are identical until Q provided K* is
never output by an oracle; K* is output only by Dec on a C != C* with dc(C) = dc* that accepts at a slot
decoding to m*: same body would mean tag != tag*, a certain reject, so it needs an Hc collision with dc*.
Hence Adv <= Pr[Q] + Hc term. (Dec(C*) evaluates G(m*, dc*) internally, which is not Q; only the comparison
leaves the oracle.)

H1 (bookkeeping on G). Abort if (i) two distinct G inputs with the same dc have equal tag parts, counting the
challenger's own G(m*, dc*); (ii) a Dec slot test accepts on a G point that was not queried before by A or by
the challenger; (iii) an Hc collision. After H1, for every (dc, tag) there is at most one "claimed" message,
and a slot test accepts iff the slot decodes to the claimed message.

H2. Draw S* at setup; at the challenge set Hs(u*, H(h)) := S*; abort if that point was already defined
(directly, or inside a Dec or Punc). Cost: (number of pre-challenge Hs evaluations) x eps_u. S* is uniform and
independent of the view before the challenge, as in the real game.

H3 (bits). Each S* key is used at most once. Let b_j be the outcome of the tag test of that use (0 if never
used). All oracle answers are functions of the non-S* keys, public values, and (b_1..b_4): on a non-challenge
query an accepting use returns the K part of the claimed message, which is in A's own G list; on Dec(C*) the
index is the first surviving j with b_j = 1. H3[beta]: use beta_j instead of the test, and never touch the S*
keys. Coupling on the same randomness, H3[b] = H2 on every run, so
Pr[Q in H2] <= sum over beta of Pr[Q in H3[beta]] = 16 Pr[Q in H3[beta], beta uniform]. This is valid for adaptive
bits and when fewer than four uses happen (unused positions are fixed to 0 and the sum only over-counts). The
S* keys, and hence the trapdoor, are not needed from here on. Honest correctness is not used.

H4 (sampler). In H3[beta] given (h, B) the game is a randomised function of the n pairs (Hid(i), s2_i), i not in
S*, of the four uniform values Hid(S*_j), and of independent coins. Replace the n pairs by the forward law
(s1 + s2 h, s2). Given (h, B) both joint laws are products, so the divergence is at most R_a^n; probability
preservation holds for the [0,1]-valued function "probability of Q given the pairs" as well as for events
(Hoelder, f^(a/(a-1)) <= f); the average over (h, B) passes through x -> x^c by Jensen because R_a is uniform
over admitted keys. Adaptivity is irrelevant: the pairs are fixed before A starts. The Renyi step must be
applied to Pr[Q], not to a difference of probabilities, and before the computational hops. (Sharper: do H4
before H3, on the game that still holds the four S* keys from Extract_B; the two laws still differ only in the
n pairs. This gives 16^c in the Renyi form and removes 16 from n eps_samp in the SD form.)

H5 (dNTRU^x). D1(h'): sample the n pairs forward with h', uniform Hid(S*_j), random beta, run H4, encrypt
honestly, answer Corr with the stored s2_i (all S* slots are erased when Corr is legal, under either reading
of open point a), output 1 iff Q. No trapdoor, no S* key.

H6 (RLWE^x). D2((a_k, b_k)_{k=0..4}): h = a_0, Hid(S*_j) = a_j, pairs forward with h, m* uniform,
(u*, v*) = Body(m*; b_0..b_4), (K_b, tag*) uniform (legitimate until Q), output 1 iff A queries G(m*, .).
Real samples: b_0 = r h + e_0, trunc(b_j) = trunc(r Hid(S*_j)) + trunc(e_j), which is Enc with shared r since
trunc is linear and chi is a product law. Compression is applied by D2 to raw samples, so no "compressed RLWE"
assumption is needed. Uniform samples: Body is independent of m*, tag* and K_b are independent of m*, beta is a
constant, so Pr[Q] <= q_G 2^-256. The unit conditioning costs 1/(1 - delta_unit) when passing to plain RLWE.

Where things are (not) needed: B is not used after H4; the S* keys are not used after H3; Hid(S*_j) only needs
to be uniform, which it is in the real game with no sampler term (the sampler term counts n pairs, not
N_slots); key-dependent answers on S* slots are handled only by the 16 guesses; Corr is handled by the forward
pairs.

What I expect the document's theorem to need beyond the listed premises: a bound eps_u that holds for the
real KeyGen h (either unconditional, or by an extra dNTRU/RLWE hop); explicit tag and dc lengths.

Part 1 completed: 2026-12-12 00:02:15 UTC

---

## Part 2: audit of sections 3.0 to 3.2 (and BURN_POOL.md sections 4 to 5)

Legend: H = holds; C = holds after the stated correction; N = does not follow. "Derived" = I re-derived it;
"recomputed" = arithmetic redone; "read" = read only.

### 2.1 Preamble, 3.0, 3.1

| Statement | Verdict | Note |
|---|---|---|
| Convention Adv = \|Pr[1 in case 1] - Pr[1 in case 0]\|; Hc and tag 256 bits; classical ROs | H | These lengths are missing from section 2, where the scheme is defined (P3). |
| 3.0: Q = "A queries G(m*, x) for some x"; every hop bounds Pr[Q] in a game the simulator runs with its own m* | H (derived) | Same event as my Part 1 up to "any x" versus "x = dc*"; the larger event costs nothing in the last game. |
| 3.1: 2N divides q - 1, delta_unit = 2^-13.0 | H (recomputed) | q - 1 = 2^13 x 1023; log2 delta_unit = -12.9987. |
| 3.1: joint distance of the revealed pairs <= (N_slots - 4) eps_samp | H (derived) | Given (h, B): stateless extraction, fresh coins, independent uniform targets, so both laws are products. |
| 3.1: Adv_RLWE(D') = (1 - delta_unit) Adv_RLWE^x(D) | H (derived) | a_0 has the same marginal in both cases; D' outputs 0 on non-units. |
| 3.1: Body for uniform b_k does not depend on m; not a uniform string | H (derived) | trunc of a uniform ring element is uniform on the kept coefficients; adding Encode(m) is a bijection. |
| 3.1: h is always a unit because f and g are invertible | read | I did not check that the generator rejects non-invertible g. If it did not, dNTRU^x would be false at the 2^-13 level; that is a matter for premise (ii). |

### 2.2 G1

| Sentence | Verdict | Note |
|---|---|---|
| Abort on an Hc collision | H | (q_c + q_D + 1)^2 / 2^257: A's queries, one per Dec, one for the challenge. Punc does not call Hc. A target-collision term would suffice; the birthday term is valid. |
| Abort if two G queries with equal dc give equal tags | H | (q_G + 1)^2 / 2^257 with the challenger's G(m*, dc*) as the "+1". This is what excludes an adversary entry (m', dc*) with tag part tag*. Worth saying in the text that the challenger's entry is counted. |
| Abort if a Dec query C != C* is accepted at a slot whose pair (m_j, dc) A never queried; dc != dc*: 2^-256 per slot | H (derived) | "Unsampled" needs one more line: the point could have been sampled inside an earlier Dec with the same dc, but (no Hc collision) that query had the same u, so it erased these slots and the present test would not run. |
| dc = dc*: body equals the challenge body, tag != tag*, the challenger's entry cannot match | H | |
| Dec queries made before the challenge exists | H (derived) | "C != C*" and "dc*" are not yet defined then. Every such slot test is against a point that is unqueried and unsampled at that time (the challenger's entry does not exist yet), so the 2^-256 case applies, including to a query that later turns out to share the challenge body. The text should say so (G4). |
| "After G1 every Dec query other than C* has at most one claimed message, from A's own list" | H | Follows from the second and third events. |
| "Dec(C*) is the one query whose reference entry is the challenger's" | **C (E1)** | True, but G1 as written leaves one case open for Dec(C*): a surviving S* slot decodes to m' != m* that A never queried, and G(m', dc*) happens to have tag part tag*. That event is in none of the three aborts (the third is restricted to C != C*; the second is about queries). The "Uses" paragraph then asserts that the bit for C* is "decodes to m*", which needs it. Correction: extend the third event to "or Dec(C*) is accepted at a slot with m_j != m* and (m_j, dc*) not queried by A". Probability at most 4 x 2^-256. |
| Pr[abort] <= ((q_c + q_D + 1)^2 + (q_G + 1)^2) / 2^257 + 4 q_D / 2^256 | H after E1 | Valid if q_D counts Dec(C*) (only the first Dec(C*) reaches a key). Then no number changes. |

### 2.3 G2

| Sentence | Verdict | Note |
|---|---|---|
| Draw S* at KeyGen, program Hs(u*, H(h)) = S* | H (derived) | In the real game Hs(u*, H(h)) is a fresh uniform tuple of four distinct slots if the point is new. S* must be drawn uniformly from ordered tuples of distinct slots, independently of (h, B), all pairs, all oracle tables and A's coins; the text says only "draw S*". In G2 (which still holds the real S* keys) the view before the challenge is independent of S*. |
| Abort if (u*, H(h)) was queried to Hs or addressed by Dec or Punc before the challenge | H | These are all the ways the point can be defined early. |
| Pr[u* = u] <= eps_u = (max mass of chi on ceil(q / 2^du) consecutive values)^N | H (derived) | For every fixed h and r, coefficient k of u* equals a given symbol iff e1_k lies in a translate of that symbol's bin, a cyclic interval of at most ceil(q / 2^du) residues; e1 has independent coefficients. The bound is unconditional: it holds for every h, so it needs neither dNTRU nor that h is a unit. (In Part 1 I expected a weaker, h-averaged or computational bound here.) It assumes Compress is the nearest-rounding map with interval bins; section 2 does not define Compress (P3). |
| Use for adaptively chosen targets | H (derived) | Every target is fixed before (r, e1) is drawn, whatever it depends on, so the union bound over at most q_s + q_D + q_P targets is valid. |
| Queries made after the challenge | H | They read the programmed value and cause no abort. Counting them in q_s + q_D + q_P only over-counts. |
| Table rows 2^-599, 2^-1449, 2^-292 | H (recomputed) | -599.0, -1449.0, -292.6; bin sizes 2, 1, 4. |

### 2.4 Uses, and the "until Q" sentence

| Sentence | Verdict | Note |
|---|---|---|
| Definition of a use; one bit per use | H after E1 (derived) | For C != C*: after G1 the slot test is true iff the slot decodes to m_g, and on a match the returned K is the K part of A's own entry. For C*: the test is true iff the slot decodes to m*, by E1 and the tag-collision abort. |
| No claimed message and C != C*: "no match" without touching the key | H | |
| Each S* key has at most one use in the whole game, before or after the challenge | H (derived) | Dec erases all four addressed slots at the end of the call in which a slot is first addressed, match or not; Punc erases without evaluating. Checked for: a slot after the first match (erased unused), a slot of a rejected query, pre-challenge queries, repeated Dec(C*). This is exactly where atomic and durable erasure is used. |
| At most 4 bits | H | |
| Every reaction to C* is a function of the bits (first surviving slot with bit 1, or reject) | H | |
| Body-equal query with another tag; query sharing u* with other v_j; another u meeting S*: ordinary uses | H (derived) | Matches the avenues of Part 1. For the body-equal query a slot decoding to m* meets the challenger's entry with tag* != tag and is "no match" with certainty, so K* is not returned. |
| Corr only after C* is punctured, when no S* key survives | H | True under both readings of "punctured" (Part 1, open point a). |
| "Until Q, (K*, tag*) is uniform and independent of the rest of the view in both cases: tag* is compared only inside Dec(C*), whose answer is fixed by the bits. So Adv in G2 <= Pr[Q in G2]." | **C (E2)** | The conclusion holds; the reason given is wrong as worded. tag* is part of C*, so it is in the view; the G value at (m*, dc*) is also compared inside a body-equal query with another tag (outcome: certain mismatch), and the string tag* can be resubmitted with other bodies (compared against other G points). What is true and sufficient: before Q the point G(m*, dc*) is unqueried by A; it is not sampled inside any pre-challenge Dec (that would need the challenge body before the challenge, excluded by the G2 abort); no oracle answer depends on its K part (Dec(C*) returns no key; a body-equal query never matches it; any other query has dc != dc*); and its tag part enters answers only through comparisons whose outcomes are the bits or are certain. Hence the cases "K real" and "K random" are identical until Q. |

### 2.5 G3[beta] and the factor 16

| Sentence | Verdict | Note |
|---|---|---|
| "For fixed randomness G3[beta0] = G2 for the true (zero-padded) bits" | H (derived) | Fix all coins and oracle tables, including the extraction coins of the S* keys (unused in G3 but part of the probability space). By induction over queries, G3[beta0(w)] gives the same answers as G2 on w. Adaptivity of the bits does not matter: beta0 is a function of w. |
| Pr[Q in G2] <= sum over 16 beta of Pr[Q in G3[beta]] | H (derived) | 1[Q in G2](w) = 1[Q in G3[beta0(w)]](w) <= sum of the 16 indicators. With fewer than four uses the padding only over-counts. Indexing bits by order of use (the text) or by key (my Part 1) both work. |
| Simulatable without S* keys | H after G1, G2 below | The simulator must recognise a use (it knows S*, the erasure map, C*, and A's G list) and must answer a non-challenge use with beta_k = 1 by the K part of the claimed message. The aborts of G1 cannot be checked on S* slots without the keys, so the game the simulator runs must be the rule-based one (finding G1). |

### 2.6 E0 to E3, D1, D2

| Sentence | Verdict | Note |
|---|---|---|
| Simulator draws m*, uses no S* key, sets tag*, K* uniform, outputs 1 iff Q | H | m* can be drawn at the start, so queries G(m*, x) before the challenge are detected. |
| E0 = G3[beta] | H | The four S* extractions are never used, so E0 uses B only for the N_slots - 4 other pairs. |
| E0 to E1 costs (N_slots - 4) eps_samp | H (derived) | Everything in the game is a (randomised) function of h, the n pairs, the four uniform Hid(S*_j) and independent coins. That the simulator's behaviour depends on the pairs is harmless: statistical distance does not grow under any such function. |
| E1 uses no trapdoor; D1 runs it | H (derived), text too short (G2) | Section 3.1 below. Corr: every S* slot is erased when Corr is legal, and D1 holds every other s2_i. |
| E2 to E3: h = a_0, Hid(S*_j) = a_j, keys from a_0, Body(m*; b_0..b_4) | H (derived) | With real samples, b_0 = r h + e_0 and trunc(b_j) = trunc(r Hid(S*_j)) + trunc(e_j): Enc with one shared r (trunc is linear; a truncated chi^N vector is chi on the kept coefficients). D2 applies Compress to the raw samples itself, so no assumption about compressed samples is needed. a_1..a_4 are uniform in R_q, not conditioned, as Hid(S*_j) is in E2. D2 never needs r. |
| Adv_RLWE^x(D2) = Adv_RLWE(D2') / (1 - delta_unit); multiplier (1 - 1/q)^-1024 = 1.000122197 | H (recomputed) | 1.0001221971. |
| Pr[Q in E3] <= q_G / 2^256 | H (derived) | In E3, h, all keys, the body, tag*, K_b, S* and beta are independent of m*; every answer before Q is a function of those. Sequential conditioning gives exactly q_G / 2^256. |
| Sum for Pr[Q in G3[beta]] | H | |

### 2.7 Accounting, and where correctness would enter

| Item | Verdict | Note |
|---|---|---|
| Factor 2 on abort terms | H | \|p1 - p0\| <= \|p1' - p0'\| + Pr[abort in case 1] + Pr[abort in case 0]. Lines 2 to 4 of the display are 2 x the G2 and G1 terms: checked term by term. |
| "D1, D2' taken for the beta that maximises" | H, not explicit (G3) | Valid but existential. Use a uniformly random beta instead: sum over beta = 16 x Pr with beta uniform, so one explicit pair (D1, D2') gives the same display. In the Renyi form this uses concavity of x^((a-1)/a): sum of 16 terms x_beta^c <= 16 (mean x_beta)^c. |
| SD form | H | |
| 16 x 131,068 = 2,097,088; last three lines 2^-125.7 at 2^64 queries | H (recomputed) | 5 x 2^-128 = 2^-125.68. |
| q_c, q_D, q_G, q_s, q_P | H | q_P enters only eps_u; q_D enters Hc collisions, eps_u and the forgery term. |
| Missing terms | none found | Hid queries: none needed (all N_slots values are fixed at setup; nothing is programmed adaptively). H(h): a constant in a one-key game. Non-unit h: KeyGen never outputs one. Tag length: present (2^-256, 2^-257). K length: irrelevant. |
| Correctness | not used (derived) | No step assumes an honest slot decodes to m*. The bits are whatever the keys produce; Q is defined by the encrypted m*; E3 has no keys for S*. A failing slot only changes which index Dec(C*) returns, which is inside the 4 bits. Decompress and dv enter no term; du enters through eps_u only. |

### 2.8 Renyi step

| Point | Verdict | Note |
|---|---|---|
| Pr[Q in E0] <= (rho_a^(N_slots - 4) Pr[Q in E1])^((a-1)/a) | H (derived) | With R_a(P \|\| Q) = (sum P^a / Q^(a-1))^(1/(a-1)): Q(E) >= P(E)^(a/(a-1)) / R_a, direction real \|\| forward as stated. |
| N_slots - 4 independent pairs given (h, B) | H | Product of the per-pair divergences. |
| Averaging over keys | H (derived) | Both joint laws share the marginal of (h, B); R_a^(a-1) of the joint laws is the average over (h, B) of the conditional values, hence at most the supremum. Needs premise (i) as a supremum over all admitted keys, which is how it is stated. |
| Adaptivity / simulator dependence on the pairs | H (derived) | Q is an event of (h, pairs, Hid(S*), S*, coins of A, oracle tables, encryption coins); all but the pairs have the same law in E0 and E1 and are independent of the pairs given h. Appending independent common components leaves R_a unchanged, so Q is an event of two joint laws at divergence at most rho_a^n. A's adaptivity is inside the event. |
| Exponent and position of 16 | H | The step is applied to Pr[Q], before the computational hops, and 16 stays outside the power. |
| Finite divergence | premise | Needs the support of the real pair inside that of the forward pair; part of premise (i). |

### 2.9 BURN_POOL.md sections 4 and 5 (inherited argument)

The G1 / G2 / counting / G3 skeleton is the same and holds with the correction paragraph at the top of
section 5. Two leftovers there, outside the claim under review: the display in section 4 has no factor 2 on
the abort terms although the correction paragraph says they carry it under the stated convention; and the
body of section 5 still says "a use exists only when the query has a claimed message", which the correction
paragraph overrides.

---

## 3. D1 and D2 written out

Common simulator Sim(h, a_1..a_4, body mode), with beta uniform in {0,1}^4:

1. S* uniform over ordered 4-tuples of distinct slots. m* uniform in {0,1}^256. tag*, K_b uniform.
2. Hid(S*_j) := a_j. For every other slot i: (s1_i, s2_i) <- D_{Z^2N, sigma}, Hid(i) := s1_i + s2_i h, keep
   s2_i. Hid outside [N_slots]: lazy uniform. alive[i] := true for all i.
3. Hs, Hc, G: lazy tables. If A queries G(m*, x) for any x: output 1 and halt.
4. Dec(C), C = (u, v, tag): S := Hs(u, H(h)), dc := Hc(u, v, H(h)). If the challenge exists and C = C*:
   ref := "challenge". Otherwise ref := the unique m in A's G list with tag part of G(m, dc) = tag (none: ref
   := none; two: halt with output 0). For j = 1..4 with alive[S_j]: if ref = none, continue; if S_j is not in
   S*, match := [Decode(v_j - trunc(u s2_{S_j})) = ref] (never true for ref = "challenge", since C* addresses S*
   slots only); if S_j is in S*, match := next unused bit of beta. On the first match stop. Set alive[S_1..S_4] :=
   false. Return: for C*, accept and j, or reject; otherwise the K part of G(ref, dc), or REJECT.
5. Punc(C): alive[S_1..S_4] := false.
6. Challenge: compute the body (u*, v*) by the body mode; if Hs(u*, H(h)) is already defined, halt with output
   0; else set it to S*. dc* := Hc(u*, v*, H(h)). Return ((u*, v*, tag*), K_b).
7. Corr: refuse unless the challenge exists and alive[S*_j] is false for all j; then return s2_i for all alive i.
8. When A halts, output 0.

- D1(h'): a_1..a_4 uniform; body mode "honest": r, e1, e2_j <- chi, body = Body(m*; r h' + e1, r a_j + e2_j).
  With KeyGen's h this is E1, with a uniform unit it is E2.
- D2((a_k, b_k), k = 0..4): h := a_0; body mode "given": body = Body(m*; b_0..b_4). D2' returns 0 if a_0 is not
  a unit and otherwise runs D2.

Neither uses B or an S* key. Cost: A's time, N_slots - 4 forward samples and ring multiplications, at most
4 q_D slot decryptions.

---

## 4. Findings

### (i) Errors (wrong or unsupported as written; none changes the bound)

- **E1. G1 does not cover Dec(C*).** First unsupported step: "Uses", sentence 2, "the use reveals one bit:
  Decode(...) equals m* (for C*)". It needs that Dec(C*) cannot be accepted at a slot decoding to an unqueried
  m' != m*, which is in none of G1's three events. Correction: add it to the third event (at most 4 x 2^-256);
  state that q_D counts Dec(C*). Displayed bound unchanged.
- **E2. "tag* is compared only inside Dec(C*)" and "(K*, tag*) is ... independent of the rest of the view".**
  False as worded (2.4). Replace by the four facts listed there. The inequality Adv in G2 <= Pr[Q in G2] holds.

### (ii) Gaps (true, not proved or not stated in the text)

- **G1. The game from G2 onwards must be the rule-based one.** The simulators cannot detect G1's abort events
  on S* slots. Say that after G1 the Dec oracle is replaced by "match iff the slot decodes to the reference
  message", which is identical until abort and needs no detection. Then G3[beta0] = G2 and E0 = G3[beta] are
  statements about that game.
- **G2. D1 and D2 are one sentence each.** The claim asks for explicit algorithms; section 3 above supplies
  them. In particular the text does not say that the E games keep G2's programming abort (step 6), nor how
  Corr and pre-challenge uses are answered.
- **G3. Choice of beta.** "The beta that maximises" is not constructive; a uniform beta gives the same display
  with one explicit pair of reductions (2.7).
- **G4. Pre-challenge Dec queries in G1.** Covered by the 2^-256 case, but the text argues only in terms of
  dc* and C*, which do not exist yet (2.2).
- **G5. Law and independence of S*.** "Draw S* at KeyGen" should say: uniform over ordered tuples of four
  distinct slots, independent of everything else.
- **G6. Earlier internal sampling of G(m_j, dc)** (2.2, third row): one line is missing.

### (iii) Assumptions confirmed as needed

- Atomic, durable erasure of all four addressed slots on every Dec and Punc. The count "one use per key" is
  the whole proof; any second use of a key is outside the theorem.
- B and the extraction coins are erased at KeyGen and never reach the adversary. (Erasing s1_i is cosmetic:
  s1_i = Hid(i) - s2_i h is public given s2_i.)
- Corr refused before the challenge and until all four S* slots are erased.
- Dec(C*) returns no key; dc covers u and all v_j but not the tag; (K, tag) come from one G call on (m, dc).
- Single challenge, single key pair. Hid(i) does not take h as input, so nothing here extends to several
  receivers without change.
- Classical random oracles: Hs is programmed adaptively and the reference message is read from A's G list.
  The statement says nothing in the quantum ROM.
- Premise (i) as a supremum over admitted keys (Renyi form) or an average (SD form); premise (ii) with
  KeyGen's actual key law, a unit h, r from chi and five samples.
- Hid uniform and independent on distinct slots; Extract stateless with fresh coins per call.

### (iv) Presentation defects

- **P1. The factor 16 is placed more loosely than needed.** Do the sampler hop on G2 (which still holds the
  four S* keys from Extract_B; the two laws still differ only in the n other pairs) and guess afterwards. SD
  form: n eps_samp + 16 (Adv_dNTRU^x + Adv_RLWE^x + q_G / 2^256), without the 2^21.0 multiplier on eps_samp
  (2^17.0 instead). Renyi form: 16^((a-1)/a) in place of 16. Derived in Part 1, H4; the document's forms are
  valid, only weaker.
- **P2. The factor 2 on abort terms** is valid; an identical-until-bad argument on each case gives the same.
  No change needed.
- **P3. Section 2 does not define** the tag, dc and K lengths, Compress, the dimension of e2_j, H, or the law
  of the Hs output. The proof depends on the first two (256 bits) and on Compress having interval bins.
- **P4. Section 3.2's game paragraph** does not say whether Dec on C != C* returns the slot index, nor which
  reading of "punctured" Corr uses. The proof covers both choices in each case.
- **P5. BURN_POOL.md** section 4 display and section 5 body are not updated to their own correction (2.9).

## 5. Part 1 theorem against the document's

| Point | Mine (Part 1) | Document | Explanation |
|---|---|---|---|
| Game sequence | abort on G / Hc events; program Hs; 4 bits; sampler; dNTRU^x; RLWE^x | same | Same route; see the disclosure about the brief's hints. |
| eps_u | expected an h-averaged max-probability, possibly needing an extra hop | unconditional product bound over e1 | The document's is better and correct; I verified it. |
| Order of sampler hop and guessing | sampler first: n eps_samp + 16(...), 16^c | guess first: 16 n eps_samp, 16 | Document is valid and looser (P1). |
| Hc term | target collision with dc* | birthday over all Hc calls | Both valid; the birthday term also makes "claimed message" well defined per body. |
| Abort factor | 1 | 2 | Both valid. |
| Dec(C*) with an unqueried mis-decoded message | counted: 4 (q_D + 1) 2^-tau | absent from the event, present in the count if q_D includes Dec(C*) | E1. |
| Q | G(m*, dc*) | G(m*, x), any x | Equivalent for the bound. |
| Reductions | one pair with random beta | maximising beta | G3. |

## 6. What the theorem does not give

- **Availability.** Every string of the right length burns four slots; no key or valid tag is needed. Anyone
  who sees an honest ciphertext in transit can make the receiver reject it by sending first any string with the
  same u (one message, no computation), or strings whose slot sets cover its four slots (about N_slots/4 Hs
  evaluations each). N_slots/4 = 32,768 chosen strings erase the whole pool. The theorem is about secrecy of K
  only; it promises nothing about delivery.
- **Forward secrecy** here means: K* stays pseudorandom against an adversary who obtains every surviving user
  key after the four slots of C* were erased. It requires that erasure is atomic with respect to releasing the
  Dec answer, durable, and not undone by backups, snapshots, replicas or rollback; that concurrent Dec calls
  on overlapping slots cannot both read a key; and that B, the extraction coins and all decryption
  intermediates are gone. A ciphertext that has been sent but not yet processed (or punctured) when the state
  leaks is not protected, and neither is anything sent afterwards. Compromise before the challenge is outside
  the game.
- **Leakage about S* keys** is bounded only in the sense that it costs a factor 16; the adversary does get up
  to four chosen one-bit predicates on those keys (Part 1, 1.2). Timing that reveals how many slots were
  tried on a non-challenge query stays within one bit per use.
- **Scope.** One challenge, one receiver, classical ROM only, conditional on premises (i) and (ii). The SD
  form is vacuous unless eps_samp is far below 2^-21 (2^-17 after P1). Honest decoding failure is a separate
  reliability question and does not enter.

## 7. Earlier reviews (read last)

- `BURN_POOL_REVIEW.md` (BP, not IB-BP): I agree with its items 1 to 6. Its pointwise argument for the factor
  16, its "no delta term" reading and its availability attacks match mine. Its recommendation to let Dec(C*)
  return the slot index is what the present game does; E1 is the residue of that change in G1.
- `REVIEW_IBE_R1` and `R2` concern the sampler premise (not reviewed here). R1's finding B1 (no code samples
  the conditioned key law for which dNTRU^x is stated) bears on premise (ii) only.
- `REVIEW_IBE_R3`, `R4`, `R5` (reliability) each state that Decompress enters 3.0 to 3.2 only through slot
  decryption, that no term depends on Decompress or dv, and R5 that correctness is not used. I reach the same
  conclusions independently (2.7). R3's eps_u figure (10/16)^1024 for variance 1 at du = 22 agrees with the
  formula.
- No disagreement with any of them. None of them reports E1, E2 or P1.

## 8. What I did and did not check

- Derived myself: the game and its open points; all attack avenues of 1.2; the hop sequence; G1 probabilities;
  the eps_u bound; one-use counting; the pointwise 16 argument; D1 / D2 oracle by oracle; the ring-LWE embedding
  with truncation and compression; the unit factor; the Renyi step including the average over keys.
- Recomputed: delta_unit, the three eps_u rows, 1.000122197, 2,097,088, 2^-125.7.
- Only read: BURN_POOL.md section 5, the earlier reviews, the lines of 4 and 4c named in 0.1.
- Not checked: sections 3.3 to 3.11 (premise i); hardness or concrete cost of dNTRU^x and RLWE (premise ii);
  that the key generator enforces invertible f and g; any code (Enc and Dec are not implemented); sections
  4b, 4c beyond the lines named; the cited literature.
