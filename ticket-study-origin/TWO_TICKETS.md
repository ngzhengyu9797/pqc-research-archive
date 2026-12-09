# Two tickets, one policy change (draft 1)

Source of rules: RFC 9846 (TLS 1.3, July 2026) sections 2.2, 2.3, 4.3.10, 4.3.11, 4.7.1, 7.1, 8, F.1.

## Setting
- Server S issues tickets under policy version P1. P1 allows key-exchange groups G_x and G_y.
- Ticket A: from a full handshake that used G_x. Its only post-quantum protection rests on assumption X.
- Ticket B: from a full handshake that used G_y (assumption Y).
- Policy P2 withdraws X for post-quantum confidentiality. Y stays approved.
- Threat (the one P2 is about): an attacker who records traffic now and can break X later
  ("harvest now, decrypt later"). The attacker cannot break X during the ticket lifetime (max 7 days, 4.7.1).
  A second, stricter threat is listed separately: X is breakable in real time.

## Facts from the key schedule (7.1)
    Early Secret     = Extract(0, PSK)                      -> 0-RTT keys, binder
    Handshake Secret = Extract(Derive(Early Secret), KEX)   -> handshake keys   (KEX = 0 in psk_ke)
    Main Secret      = Extract(Derive(Handshake Secret), 0) -> application keys, resumption secret
    next PSK         = Expand(resumption secret, ticket_nonce)
- The recorder of the original G_x handshake who later breaks X learns that session's secrets,
  including the resumption secret, and the ticket nonce (sent under those keys). So PSK_A is known to them; PSK_B is not.
- 1-RTT keys of a resumed session depend on (PSK, fresh KEX). They stay secret if either input is secret,
  assuming Extract is a PRF in both arguments (the usual assumption in TLS 1.3 analyses; not proven here).
- 0-RTT keys depend on the PSK only.
- The only resumption rule in the RFC about the original connection is "same KDF hash" (4.7.1). Nothing ties a ticket to its original group.

## Taint rule (what a peer needs to track: one bit per stored secret)
    tainted(full handshake)          = group not approved under current policy
    tainted(resumed session)         = tainted(PSK) AND (no fresh KEX OR fresh KEX group not approved)
    tainted(0-RTT data)              = tainted(PSK)
    tainted(ticket from session s)   = tainted(s)
A fresh approved exchange cleans the lineage. A clean PSK keeps a session clean even over a withdrawn group.

## Expected outcome per use (harvest-now-decrypt-later threat)
| Use of ticket | Ticket A (tainted) | Ticket B (clean) |
|---|---|---|
| psk_ke (no fresh exchange) | Refuse; full handshake | Accept |
| psk_dhe_ke, fresh group approved | Accept; session and its new tickets are clean | Accept |
| psk_dhe_ke, fresh group withdrawn | Refuse; full handshake with approved group | Accept (PSK carries it); new tickets clean |
| 0-RTT data | Client must not send; server must not accept | Accept |
| New ticket issued on the resumed session | Label by the rule above, not copied from the old ticket | same |

## Who decides, with what information
- Server: needs the original group (or the taint bit) inside the ticket state, plus the policy version/time it was issued under.
  Stock tickets do not expose this to policy by default; it must be put there (OpenSSL ticket appdata, Go SessionState.Extra).
- Client: needs the same bit stored with its cached session, because 0-RTT data leaves before the server can refuse.
  The server cannot protect a client that has not learned P2. Only the client can prevent tainted 0-RTT.
- Fallback: the client always sends a key_share with the PSK (2.2 SHOULD), so the server can ignore the ticket and
  run a full authenticated handshake in the same flight. No extra round trip unless the group must change (HelloRetryRequest).

## Stricter threat: X breakable in real time
Then PSK_A no longer authenticates the server. Every use of ticket A must be refused, including psk_dhe_ke.
Ticket B is unaffected. This is the only case where "refuse A, keep B" is forced for ordinary resumption.

## Things this page predicts and the experiment must test
1. With psk_dhe_ke and no 0-RTT, changing the allowed group list alone already gives the right answer for both tickets
   under the harvest threat. Provenance tracking would then add nothing.
2. Provenance matters for psk_ke, for 0-RTT, and under the real-time threat.
3. "Invalidate all" is always safe and costs one full handshake per live ticket.

## Outcome of the predictions (measured 2026-12-10, see harness/matrix_1000.log)
1. Confirmed. psk_dhe_ke without 0-RTT: stock (group list changed) and selective made identical decisions (1000/1000 resumed, 0 prohibited).
2. Confirmed. Stock accepted prohibited uses in psk_ke (341/1000, and they persist through renewed tickets),
   0-RTT from clients without the policy (352 accepted), and the real-time-break case (693).
3. Confirmed. Flush-all: 0 prohibited, 0 eligible preserved, 1000 full handshakes.
Not verified: the dual-PRF assumption behind the taint rule; papers 2026/819 and 2026/1703 in full (download blocked).
