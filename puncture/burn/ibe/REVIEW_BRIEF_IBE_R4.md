# Brief for a fresh reader: the outer burn-pool theorem of IB-BP (section 3.2), revision `ibe-burn-review-r4`

Repository: https://github.com/ngzhengyu9797/pqc-research-archive, tag `ibe-burn-review-r4`. Use the tag
throughout; do not use `main`. Documents: `puncture/burn/ibe/IBE_BURN.md` sections 2, 3.0, 3.1, 3.2 and
`puncture/burn/BURN_POOL.md` sections 2 to 5 (scheme BP, its security game and `burn_dec`, which IB-BP reuses).
This is a research design study. Nothing in it has had human cryptographic review, and this is not one either.

## The one claim to check
For the scheme IB-BP of section 2 in the game of section 3.2 (the stateful puncturable-KEM chosen-ciphertext
game of BURN_POOL.md section 3 with user keys in place of seeds; classical random oracles Hid, Hs, Hc, G; atomic
and durable erasure), does the displayed bound "Renyi form" of section 3.2 hold for every adversary, with the
terms as defined in 3.1? Likewise the "SD form". The reductions D1 and D2' must be explicit algorithms that can
answer every oracle query of the adversary with the inputs they are given.

Taken as premises, not to be re-proved: (i) the sampler statement, i.e. a bound rho_a on the order-a Renyi
divergence of one revealed pair (Hid(i), s2_i) from the forward law, uniform over admitted keys (sections 3.3
to 3.11 argue it; do not review them); (ii) decision-NTRU and five-sample ring-LWE as defined in 3.1, which
stay symbolic. Honest decoding failure (sections 4b, 4c) is not part of the claim, but say whether the
theorem silently uses correctness anywhere.

## Order of work (important)
Part 1 before Part 2. For Part 1 read only: IBE_BURN.md sections 2, 3.1 and the first paragraph of 3.2 (the
game, up to and excluding "G1."), and BURN_POOL.md sections 2 and 3. Do not read BURN_POOL.md sections 4 to 5,
`BURN_POOL_REVIEW.md`, IBE_BURN.md from "G1." onwards, or any `REVIEW_*.md` file until Part 1 is written
down with a timestamp. Say in the report that you did, and disclose any deviation.

## Part 1: your own analysis
1. Write the game precisely as you understand it from the permitted text: every oracle, what each returns, when
   Corr is allowed, what state changes on Dec and Punc, what the challenge is. List every point where the text
   leaves the game ambiguous and the reading you chose.
2. Attack it. Try to find an adversary that distinguishes K real from random, or that learns information about
   an S* user key, through: decryption queries related to the challenge (same u with other v_j; same body with
   another tag; another u whose slot set meets S*; replays; queries before the challenge that address slots the
   challenge will use), the accept/reject and slot-index answers, the order in which slots are tried, puncture
   and corruption timing, and the random oracles (including programming or guessing Hs, Hid, Hc, G). For each
   avenue say what it yields and at what cost.
3. State the strongest theorem you believe is true and sketch its proof: the sequence of games, what each hop
   costs, where the trapdoor must not be used, where the identity keys of the four challenge slots are (not)
   needed, how the adaptive, key-dependent decryption answers on challenge slots are handled, and how
   compression is handled in the ring-LWE step.

## Part 2: audit of sections 3.0 to 3.2
Now read 3.0 to 3.2 in full, and BURN_POOL.md sections 4 to 5 for the argument it inherits. For every sentence
of the proof say: holds, holds after a stated correction, or does not follow, and give the first unsupported or
wrong step where it does not. In particular:
- G1: each of the three abort events and its probability, including the case dc = dc*; whether "at most one
  claimed message" follows; whether Dec queries made before the challenge exists are covered.
- G2: programming Hs(u*, H(h)) = S*; the abort event; the bound eps_u and its use for adaptively chosen
  targets and for queries made after the challenge; whether S* drawn at KeyGen is distributed as in the real
  game (four distinct slots) and independent of what it must be independent of.
- "Uses": that each S* key is used at most once in the whole game, that a use reveals one bit, that at most 4
  bits are revealed in total, and that every reaction to C* is a function of those bits. Check Punc, the
  matching slot index, and erasure of slots after the first match.
- "Until Q, (K*, tag*) is uniform and independent of the view": check against Dec(C*) and against queries
  that share dc* or tag*.
- G3[beta] and the factor 16: is the sum over 16 guesses a valid bound on Pr[Q in G2] when the bits are
  adaptive and when fewer than four uses happen? Is each G3[beta] simulatable without the S* keys?
- E0 to E3: that E1 needs no trapdoor and no S* key; that D1 can simulate everything, including Corr; that D2
  embeds the five samples correctly (h = a_0 a unit, Hid(S*_j) = a_j, shared r, the truncation and the
  compression), that Body for uniform b_k is independent of m*, and the unit conditioning factor.
- The Renyi step: probability preservation applied to the event Q for N_slots - 4 independent pairs given
  (h, B); whether averaging over keys is handled; whether the adversary's adaptivity or the simulator's
  dependence on the pairs breaks the "event of the joint law" form; the exponent and where the factor 16 sits.
- Accounting: the factor 2 on abort terms, the collision terms, every query count (q_c, q_D, q_G, q_s, q_P),
  and whether any term is missing (for example for Hid queries, for the tag length, for H(h) collisions, for
  non-unit h).
- What the theorem does not give: say plainly what an adversary who can inject ciphertexts can still do
  (availability), what "forward secrecy" means in this game and what it requires of erasure, and whether the
  statement is classical-ROM only.
Compare your Part 1 theorem with the document's and explain every difference.
Only after all of the above, read `../BURN_POOL_REVIEW.md` and the `REVIEW_*.md` files in `ibe/` and note any
disagreement.

## Deliverable
A Markdown report attached to your final message. Verdict on the claim: holds, holds after a stated
correction, or does not follow. Separate (i) errors, (ii) gaps (steps that are true but not proved in the
text), (iii) assumptions you confirm are needed, (iv) presentation defects. Say what you derived yourself,
what you only read, and what you did not check. Do not open a PR, do not push, do not move the tag.

## Known before review (no conclusions)
- Section 3 was rewritten three times after AI reviews of earlier forms; the current form of 3.2 has had no
  independent reader.
- Enc and Dec of IB-BP are not implemented; only key extraction is prototyped.
