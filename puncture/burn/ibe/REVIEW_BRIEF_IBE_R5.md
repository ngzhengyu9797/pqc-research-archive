# Brief for a fresh reader: revised hybrid ordering and G1 wording in IB-BP section 3.2, revision `ibe-burn-review-r5`

Repository: https://github.com/ngzhengyu9797/pqc-research-archive, tag `ibe-burn-review-r5`. Use the tag
throughout; do not use `main`. Document: `puncture/burn/ibe/IBE_BURN.md` sections 2, 3.0, 3.1, 3.2
(`puncture/burn/BURN_POOL.md` sections 2 to 3 for the game it reuses). This is a research design study. Nothing
in it has had human cryptographic review, and this is not one either.

This is a focused check of two changes made to section 3.2 since tag `ibe-burn-review-r4`
(`git diff ibe-burn-review-r4 ibe-burn-review-r5 -- puncture/burn/ibe/IBE_BURN.md`). It is not a second full
review of the theorem.

Premises, not to be re-proved: the sampler statement (a bound rho_a on the order-a Renyi divergence, Prest 2017
definition, of one revealed pair (Hid(i), s2_i) from the forward law, for every admitted key; and eps_samp as
defined in 3.1), decision-NTRU and five-sample ring-LWE as defined in 3.1 (symbolic).

## Order of work
Do Part 1 before reading the paragraphs "Order of the next two steps", "G2s", the new "G3[beta]" paragraph, the
"Renyi form" paragraph, the record "Reading of tag `ibe-burn-review-r4`", or any `REVIEW_*.md` file. For Part 1
read section 2, 3.0, 3.1 and 3.2 up to and including the paragraph that begins "Until Q the cases". Write Part 1
down with a timestamp before going on, and disclose any deviation.

## Part 1: your own derivation
Take as given (it was reviewed at r4) that after the aborts of G1 and G2 the advantage is at most Pr[Q in G2],
that every key of a challenge slot (S*) is used at most once and reveals one adaptive bit per use, at most four
bits in all, and that with the four S* keys never read and the other N_slots - 4 pairs forward sampled, the
probability of Q is at most L = Adv_dNTRU^x(D1) + (1 - 1/q)^-1024 Adv_RLWE(D2') + q_G / 2^256.
Two steps remain between Pr[Q in G2] and L: replacing the N_slots - 4 revealed pairs by forward samples
(statistical distance n eps_samp, or Renyi probability preservation with rho_a^n), and guessing the four bits.
Derive the best bound you can prove for each order of these two steps, in both the statistical-distance and
the Renyi version. For each order say exactly which game the sampler transfer is applied to, who runs that game
and with which secrets, on which probability space the transfer is made, and what could go wrong (adaptive
bits that depend on the S* keys, the S* keys being extracted with the same basis B as the other pairs, the
adversary's adaptivity, averaging over keys and over S*, where the exponent (a-1)/a and the factor 16 end up).

## Part 2: audit of the changed text
1. Game G2s and the product-law argument: is each sentence true? In particular: that conditional on (h, B, S*)
   the N_slots pairs are independent in both games; that the four S* pairs have the same law in both; that B
   enters the run only through the pairs; that Q is an event of the listed inputs; that the transfer is made on
   the unconditional probability of Q; the SD line; the Renyi line including the averaging over (h, B, S*) and
   the direction of the divergence.
2. G3[beta] defined on G2s: does the pointwise argument (G3[beta0] = G2s for the true bits) still hold; do the
   "Uses" and "until Q" paragraphs really not depend on the law of the keys; is E1 = G3[beta] run without B and
   without S* keys; is the sum over 16 beta equal to 16 times the uniform-beta probability bounded by L with one
   explicit pair D1, D2'?
3. The two displays (SD form and Renyi form): do they follow, with the factor 2 on the abort terms and no other
   term changed? Recompute: the multiplier 131,068; 16^(512/513); and, for an illustrative inner value
   L = 2^-128 with ln(rho_513^n) <= 1.278840598535e-3, the Renyi contribution before the abort terms.
4. Dependent figures elsewhere that were updated for the new order (search the diff): the table row and two
   sentences in 3.3 about the SD multiplier, the "2^-123.75" sentence in 3.3, the three-route table in 3.5
   (routes A and B), and the sentence at the end of the r1 record in 3.11. Is each new figure right and each
   earlier figure correctly labelled as earlier?
5. G1 wording: (a) the tag-collision event now requires distinct G inputs: is the birthday term
   ((q_c + q_D + 1)^2 + (q_G + 1)^2) / 2^257 still a valid bound for the Hc and tag collision events as
   worded? (b) the new paragraph on a pair (m_j, dc) decoded at two slots of one Dec call, and on Dec queries
   made before the challenge: true, and is 4 q_D / 2^256 still enough for the third and fourth events?
6. Anything in the diff that weakens or contradicts a statement that held at r4.
Then read the r4 record in 3.2 and `REVIEW_IBE_R6_outer_theorem_fresh_reader.md` (its Part 1, H4, and P1) and
note any disagreement.

Out of scope: sections 3.3 to 3.11 beyond the figures named in item 4, sections 4 onwards (the diff also
touches one sentence of 4b(b) about a minimum-distance decoding rule; check it if you wish with
`fail/mindist_check.py`, it is used by no bound), hardness of the assumptions, any parameter choice.

## Deliverable
A Markdown report attached to your final message. Verdict per item: holds, holds after a stated correction, or
does not follow, with the first wrong or unsupported step. Separate errors, gaps, and presentation defects. Say
what you derived yourself, what you only read, and what you did not check. Do not open a PR, do not push, do not
move any tag.
