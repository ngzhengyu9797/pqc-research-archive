#!/usr/bin/env python3
"""IB-BP configuration 2, end-to-end PROTOTYPE, test encoding "IBBP-P4c2-t1" (PILOT4_N2048.md section 5).
Exploratory research code: Python, not constant time, no side-channel protection, hardness assumptions symbolic, nothing
adopted.  The encodings below are TEST encodings fixed for P4; they are not a proposed wire format.

Parameters: N = 2048, q = 16760833, chi = CBD2 (variance 1), du = 24, dv = 4, rep = 1, L = 256 message coefficients
(coefficients 0..255 of the product: "trunc"), four slots per ciphertext, pool of S slots (S is part of the public key).
Byte encodings (all integers little-endian):
  pk       h: 2048 coefficients in [0, q), 3 bytes each                                             6,144 B
  pkh      SHA3-256(LBL "pk" 00 || N u16 || q u32 || du u8 || dv u8 || rep u8 || S u32 || pk)          32 B
  u        Compress(r h + e1, 24): 2048 values in [0, 2^24), 3 bytes each                            6,144 B
  v_j      Compress(trunc(r Hid(S_j)) + e2_j + Encode(m), 4): 256 values in [0, 16), low nibble first  128 B
  ct       u || v_1 || v_2 || v_3 || v_4 || tag                                                      6,688 B
  m        32 bytes; bit i of m is (m[i >> 3] >> (i & 7)) & 1; Encode(m)_i = bit_i * (q + 1) / 2
Compress(y, d) = floor((2^d y + floor(q/2)) / q) mod 2^d;  Decompress(z, d) = floor((q z + 2^(d-1)) / 2^d).
Domain separation: every hash is SHAKE256 or SHA3-256 of  LBL || name || 00 || fixed-length fields, LBL = "IBBP-P4c2-t1/":
  Hs  slots:  SHAKE256(LBL "Hs" 00 || pkh || u); consecutive u32 words masked to bitlen(S - 1) bits; a word >= S or equal to
              an earlier slot is skipped (rejection: no modulo bias); the first four kept words are S_1..S_4 (distinct, ordered).
  Hc  dc   =  SHA3-256(LBL "Hc" 00 || pkh || u || v_1 || v_2 || v_3 || v_4)
  G   K || tag = SHAKE256(LBL "G" 00 || m || dc), 32 + 32 bytes
  Hid(i)      extract_bench.hid(i): SHAKE256("IB-BP Hid" || i u32 || ctr u32), 24-bit words, rejection to [0, q)
              (the existing identity hash of the archive; its label is disjoint from LBL)
  coins       TEST derandomisation only: m, r, e1, e2_j = SHAKE256(LBL "m" / "cbd" 00 || coins || index); a sender uses fresh randomness.
Any 6,688-byte string parses (u words >= q are accepted by Decompress; there is no canonicity check): rejection is by the tag only.
Enc and the slot-level decryption are here; the receiver's state machine (burn before release) is c2_store.py."""
import hashlib, hmac, struct
import numpy as np
import setup_v1 as v1
from setup_v1 import eb, N, Q
assert (N, Q) == (2048, 16760833)
DU, DV, REP, L, NSLOT = 24, 4, 1, 256, 4
UB, VB, TB, MB = N * 3, L // 2, 32, 32; CTB = UB + NSLOT * VB + TB; assert CTB == 6688
LBL = b"IBBP-P4c2-t1/"; HALF = (Q + 1) // 2
def _x(name, *parts, n=32): return hashlib.shake_256(LBL + name + b"\x00" + b"".join(parts)).digest(n)
def _h(name, *parts): return hashlib.sha3_256(LBL + name + b"\x00" + b"".join(parts)).digest()
def pack24(a): return np.asarray(a, dtype="<u4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
def unpack24(b):
    x = np.zeros((len(b) // 3, 4), dtype=np.uint8); x[:, :3] = np.frombuffer(b, dtype=np.uint8).reshape(-1, 3); return x.view("<u4").reshape(-1).astype(np.int64)
def pack4(a):
    a = np.asarray(a, dtype=np.uint8); return (a[0::2] | (a[1::2] << 4)).tobytes()
def unpack4(b):
    x = np.frombuffer(b, dtype=np.uint8); o = np.empty(2 * len(x), dtype=np.int64); o[0::2] = x & 15; o[1::2] = x >> 4; return o
def comp(y, d): return ((np.asarray(y, dtype=np.int64) << d) + Q // 2) // Q % (1 << d)
def decomp(z, d): return (np.asarray(z, dtype=np.int64) * Q + (1 << (d - 1))) >> d
def mbits(m): return np.unpackbits(np.frombuffer(m, dtype=np.uint8), bitorder="little").astype(np.int64)
def bits_m(b): return np.packbits(np.asarray(b, dtype=np.uint8), bitorder="little").tobytes()
def cbd2(coins, idx, n):
    b = np.unpackbits(np.frombuffer(_x(b"cbd", coins, bytes([idx]), n=n // 2), dtype=np.uint8), bitorder="little").astype(np.int64).reshape(n, 4)
    return b[:, 0] + b[:, 1] - b[:, 2] - b[:, 3]
class PublicKey:
    def __init__(self, h, S):
        self.h = np.asarray(h, dtype=np.int64); assert len(self.h) == N and 0 <= self.h.min() and self.h.max() < Q and S >= 2 * NSLOT
        self.S = S; self.bytes = pack24(self.h); self.pkh = _h(b"pk", struct.pack("<HIBBBI", N, Q, DU, DV, REP, S), self.bytes); self._hid = {}
    def hid(self, i):
        if i not in self._hid: self._hid[i] = np.asarray(eb.hid(i), dtype=np.int64)
        return self._hid[i]
def slots(ub, pkh, S):
    """Hs: four distinct slot indices in [0, S), in order"""
    mask = (1 << (S - 1).bit_length()) - 1; n = 64
    while True:
        x = _x(b"Hs", pkh, ub, n=4 * n); out = []
        for k in range(n):
            w = int.from_bytes(x[4 * k:4 * k + 4], "little") & mask
            if w < S and w not in out:
                out.append(w)
                if len(out) == NSLOT: return out
        n *= 2                                            # SHAKE output is a prefix-consistent stream: the same words, then more
def bind(pkh, body): return _h(b"Hc", pkh, body)
def kdf(m, dc):
    x = _x(b"G", m, dc, n=64); return x[:32], x[32:]
def enc(pk, coins):
    """returns (ct, K, slots).  coins: 32 bytes (test derandomisation)"""
    m = _x(b"m", coins); r = cbd2(coins, 0, N); e1 = cbd2(coins, 1, N)
    ub = pack24(comp((eb.negmul(r, pk.h) + e1) % Q, DU)); S = slots(ub, pk.pkh, pk.S); body = ub
    for j, i in enumerate(S):
        body += pack4(comp((eb.negmul(r, pk.hid(i))[:L] + cbd2(coins, 2 + j, L) + mbits(m) * HALF) % Q, DV))
    K, tag = kdf(m, bind(pk.pkh, body)); return body + tag, K, S
def parse(ct):
    """(u bytes, [v_1..v_4 bytes], tag) of a 6,688-byte string; None for any other length"""
    if not isinstance(ct, (bytes, bytearray)) or len(ct) != CTB: return None
    return bytes(ct[:UB]), [bytes(ct[UB + j * VB:UB + (j + 1) * VB]) for j in range(NSLOT)], bytes(ct[UB + NSLOT * VB:])
def slot_message(s2, ud, vb):
    """m' = Decode(Decompress(v_j) - trunc(s2 u')) for one slot; s2: list of integers, ud: decompressed u"""
    if max(abs(int(x)) for x in s2) < 2 ** 17: p = eb.negmul(s2, ud)[:L]
    else: p = np.array([int(x) % Q for x in v1.rc.exmul([int(x) for x in s2], [int(x) for x in ud])[:L]], dtype=np.int64)
    w = (decomp(unpack4(vb), DV) - p) % Q; return bits_m(((w + Q // 4) % Q) // HALF)
def trial(pkh, ct, keys):
    """keys: the four user keys in slot order, None for a slot that was not alive.  Returns (K or None, index of the slot that matched or None).
    Tries the available slots in order until the tag matches."""
    ub, vs, tag = parse(ct); dc = bind(pkh, ct[:UB + NSLOT * VB]); ud = decomp(unpack24(ub), DU)
    for j, s2 in enumerate(keys):
        if s2 is None: continue
        K, t = kdf(slot_message(s2, ud, vs[j]), dc)
        if hmac.compare_digest(t, tag): return K, j
    return None, None
