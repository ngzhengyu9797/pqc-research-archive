# Recovery after state exposure: one-page feasibility calculation

Status: calculation only, no code. Costs are my earlier measurements on one VM; recovery figures are reasoning, not tests.
Correction (later the same day): the HQC-3 figures below were noisy means. Pinned-core medians are keygen 171k, encaps 329k, decaps 807k, so a full exchange is 1,307k cycles (16.6 ordinary messages) and 10% CPU needs N >= 166. The verdict is unchanged.


## Scenario
An observer copies one party's conversation state once, then only records traffic. ML-KEM gives no confidentiality,
so only a fresh HQC-3 secret the observer cannot compute restores it. Question: after how many delivered messages,
in each direction, is a later message confidential again, and at what cost?

## Inputs (measured here, cycles)
| | Key generation | Encapsulation | Decapsulation | Public key | Ciphertext |
|---|---|---|---|---|---|
| ML-KEM-768 | 35,400 | 35,000 | 38,600 | 1,184 B | 1,088 B |
| HQC-3 | 253,000 | 489,000 | 1,260,000 | 4,514 B | 8,978 B |

Ordinary message (hedge design): one ML-KEM-768 encapsulation and decapsulation, 73,600 cycles over both ends, 1,088 B.

## Two limits that hold for any protocol
- **Limit 1, receiver exposed.** If the copied state is the receiver's, no message to that receiver is confidential until
  the receiver has delivered something new to the sender. The observer can run the receiver's own code on the copy.
  A one-way conversation to an exposed receiver never recovers. Recovery must wait for a reply or an automatic receipt.
- **Limit 2, sender exposed.** If the copied state is the sender's and the sender still holds a receiver public key whose
  private key was not copied, the sender's very next message can be confidential: zero replies needed. The sender
  encapsulates to that key with fresh randomness. Messages towards the exposed party need one delivered message from it
  (carrying a new public key) first.

## Cost of periodic HQC-3
One complete exchange = key generation + encapsulation + decapsulation = 2,002,000 cycles (1,513,000 on the key owner,
489,000 on the other side) and 13,492 B, one delivered message each way. That equals 27.2 ordinary messages of CPU and 12.4 of bytes.
The 44% figure counts encapsulation only; with key generation and decapsulation the total is 4.1 times larger.

| Messages per exchange (N) | Extra CPU per message, both ends | Extra bytes per message | Recovery bound |
|---|---|---|---|
| 32 | 62,600 cycles (+85%) | 422 B (+39%) | 32 messages + 1 each way |
| 64 | 31,300 (+43%) | 211 B (+19%) | 64 + 1 each way |
| 128 | 15,600 (+21%) | 105 B (+10%) | 128 + 1 each way |
| 256 | 7,800 (+11%) | 53 B (+5%) | 256 + 1 each way |
| 1,024 | 2,000 (+3%) | 13 B (+1%) | 1,024 + 1 each way |

- Rule of thumb: CPU overhead = 27.2 / N, byte overhead = 12.4 / N. "Close to ML-KEM-768" (within 10% CPU) needs N of at least 272.
- In time: recovery = N / message rate. At N = 272: 4.5 minutes at 1 message per second, 4.5 hours at 1 per minute, 27 days at 10 per day.
- For slow conversations a time rule (as in PQ3: at least every 7 days) must replace the count. One exchange is about 1 ms of CPU, so only the 13.5 KB matters there.
- If the exposed party's key for an exchange was generated before the copy, that exchange protects nothing; add one more exchange.

## Recovery by delivery pattern (HQC-3 in every design, exchange every N messages)
| Pattern | Periodic complete exchange, acks and retries (the baseline) | Sender-only refresh to the receiver's last key | Braid-style 32 B chunks |
|---|---|---|---|
| Two-way, both online | Up to N, then 1 delivered each way | Same | About 142 messages one way, then 281 the other (my estimate: key and ciphertext size / 32 B) |
| One-way, receiver online | Up to N, then one receipt; waits for a receipt, not a human reply | Sender exposed: up to N, no receipt needed | Needs hundreds of receipts |
| One-way, receiver unreachable, sender exposed | **Never, until the receiver returns** | **Up to N messages** | Never |
| One-way, receiver exposed | Never until the receiver sends (Limit 1) | Same | Same |
| Loss rate p | Each of the two transfers resent 1/(1-p) times: bytes x1.11 at 10%, x1.43 at 30%; CPU unchanged | One transfer resent | Built in (erasure code) |
| Reordering | Message keys tagged by exchange number and counter; keep the previous exchange's keys for late arrivals | Same | Built in |

- The 1.03x hedge mixed every message in strict order, so one lost message broke it. All three designs above need per-exchange keys instead.
- PQ3 and Braid as deployed use ML-KEM, so under this scenario's assumption they never recover; they are baselines for mechanism only.
  PQ3 rekeys about every 50 messages and at least every 7 days, needs a message each way, and uses receipts while the peer is online.
  Braid states that a one-way conversation never heals; with ML-KEM-768 and 32 B chunks it needs 3 header, 30 ct1, 36 key-vector and 5 ct2 messages per exchange.
- Sender-only refresh costs 489,000 sender cycles and 8,978 B per refresh, plus 1,260,000 receiver cycles when the receiver returns: at N = 256, +9% CPU and +3% bytes.
  Reusing the receiver's key costs no forward secrecy for undelivered messages, because an unreachable receiver's state is frozen and can decrypt them all anyway.

## Decision rule applied
- **A gap exists against the stated baseline:** one-way traffic to an unreachable receiver after the sender's state is copied
  (for example a phone inspected while the recipient is offline, or a sensor writing to a store-and-forward collector).
  The baseline never recovers; Limit 2 says recovery is possible within N messages.
- **The change that closes it is not new.** Encapsulating to the receiver's key on every send, so a sender recovers without a reply,
  is one-way ratcheted key exchange (Poettering and Rösler, ePrint 2018/296). A search result shows a project (Zerion) doing a fresh ML-KEM
  encapsulation to the peer's advertised key on every frame; I read only the snippet. Doing it every N messages with HQC-3 is a parameter choice.
- **Verdict: close the idea at the calculation stage.** Periodic HQC-3 plus the known sender-only refresh meets every target I can state at under 10% CPU.
  The one remaining lead is a link where the receiver can never reply: forward secrecy there needs a key that updates on the receiver alone,
  and I have not checked whether an efficient post-quantum one exists.

## Sources
Apple PQ3 blog and Stebila's analysis (ePrint 2024/357); Signal ML-KEM Braid specification, sections 2.1, 3.1, 3.4; Signal SPQR blog;
Dodis et al., "Triple Ratchet"; Poettering and Rösler, ePrint 2018/296.
