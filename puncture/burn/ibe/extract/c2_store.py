#!/usr/bin/env python3
"""Receiver state for the configuration 2 prototype (PILOT4_N2048.md sections 5-6): fixed-size records, burn BEFORE release.
Exploratory research code.  NOT a claim of durable or physical erasure: see "what this does not give" below.

File layout (4,096-byte blocks): blocks 0 and 1 = two copies of the header; block 2 + i = record of slot i.
Header (little-endian): "IBBPSTO1" | seq u64 | epoch u64 | S u32 | pkh 32 | intent u8 | 4 x slot u32 | zeros | SHA3-256 of bytes [0, 4064).
   The valid copy with the larger seq is current; each update writes the OTHER copy with seq + 1 (a torn header write leaves the old one).
   epoch = number of burn operations begun.  intent = 1: the four listed slots must be burnt (write-ahead).
Record, live: "IBR1" | slot u32 | k u8 (= 12) | 3 zero bytes | pkh 32 | payload length u32 | 3,904-byte payload (Rice k = 12 code of
   s2, zero padded) | 112 zero bytes | SHA3-256 of bytes [0, 4064).     Record, burnt: 4,096 zero bytes.
   Anything else (bad checksum, wrong slot / pkh, undecodable payload, nonzero padding) is treated as NOT ALIVE and is zeroed like the rest.
   A key whose Rice code exceeds 3,904 bytes raises PayloadOverflow in put(); pool generation then leaves that slot burnt from birth.

burn_and_take(slots) -- the only way key material leaves the store:
   0 take the exclusive lock (flock on the file; a mutex in the simulator); re-read the header
   1 recover: if the header carries an intent, zero those slots, sync, clear the intent, sync
   2 read the four records into memory
   3 write header(epoch + 1, intent = slots); SYNC                         <- from here on the four slots WILL be burnt
   4 overwrite the four records with zeros; SYNC
   5 write header(intent cleared); SYNC;  anchor.advance(epoch)            (anchor: optional monotonic counter kept elsewhere)
   6 return the keys read in 2 (None for a slot that was not alive); unlock
   The caller (decapsulate) computes K only from that return value, so no K is released unless step 4's sync has returned.
   A crash before the intent header reaches the medium leaves the state unchanged (that can happen before 3's sync returns, not
   after); once it is on the medium, recovery (step 1 of the next open / call) completes the burn.
open(): if an anchor is given and header.epoch < anchor value -> RollbackDetected (the store is older than the counter).
What this does not give: (a) physical erasure -- overwriting a block in place does not remove older copies kept by the storage
   stack (flash translation layers, copy-on-write or snapshotting filesystems, journals in data mode, backups, swap, hibernation
   images); (b) erasure of the in-memory copies (Python objects are not wiped); (c) rollback detection without an anchor that the
   adversary cannot roll back together with the file, and none against an adversary who can EDIT the file (the checksums are
   unkeyed); FileAnchor is a stand-in: its update is not atomic and a missing file reads as 0; (d) sync semantics stronger than what os.fsync provides on the platform."""
import os, struct, hashlib, threading
BLK = 4096; PAY = 3904; RICE_K = 12; HDR_MAGIC = b"IBBPSTO1"; REC_MAGIC = b"IBR1"; NHDR = 2
class StoreError(Exception): pass
class PayloadOverflow(StoreError): pass
class HeaderCorrupt(StoreError): pass
class RollbackDetected(StoreError): pass
class WrongKey(StoreError): pass
class SimulatedCrash(BaseException): pass

class RealFile:
    def __init__(self, path, create=False):
        self.path = path; self.fd = os.open(path, os.O_RDWR | (os.O_CREAT if create else 0), 0o600); self.pid = os.getpid(); self._m = threading.Lock()
    def pread(self, n, off):
        b = os.pread(self.fd, n, off); return b + bytes(n - len(b))
    def pwrite(self, b, off): os.pwrite(self.fd, b, off)
    def sync(self): os.fsync(self.fd)
    def lock(self):
        """flock excludes other open file descriptions only (P4 reader, E1): a mutex excludes threads sharing this handle, and a
        handle inherited through fork is reopened so that parent and child hold different descriptions."""
        import fcntl
        if os.getpid() != self.pid: self.fd = os.open(self.path, os.O_RDWR); self.pid = os.getpid(); self._m = threading.Lock()
        self._m.acquire(); fcntl.flock(self.fd, fcntl.LOCK_EX)
    def unlock(self):
        import fcntl; fcntl.flock(self.fd, fcntl.LOCK_UN); self._m.release()
    def close(self): os.close(self.fd)
class SimDisk:
    """durable image + writes not yet synced.  crash(mode): 'drop' loses every unsynced write, 'keep' keeps all,
    ('prefix', k) keeps the first k.  Whole-block writes are atomic in this model (an assumption about the device)."""
    def __init__(self, image=b""): self.durable = bytearray(image); self.pending = []; self._l = threading.Lock(); self.syncs = 0
    def _apply(self, img, b, off):
        if len(img) < off + len(b): img.extend(bytes(off + len(b) - len(img)))
        img[off:off + len(b)] = b
    def view(self):
        img = bytearray(self.durable)
        for b, off in self.pending: self._apply(img, b, off)
        return img
    def pread(self, n, off):
        b = bytes(self.view()[off:off + n]); return b + bytes(n - len(b))
    def pwrite(self, b, off): self.pending.append((bytes(b), off))
    def sync(self):
        for b, off in self.pending: self._apply(self.durable, b, off)
        self.pending = []; self.syncs += 1
    def crash(self, mode):
        keep = self.pending if mode == "keep" else [] if mode == "drop" else self.pending[:mode[1]]
        for b, off in keep: self._apply(self.durable, b, off)
        self.pending = []
    def lock(self): self._l.acquire()
    def unlock(self): self._l.release()
    def close(self): pass
class MemAnchor:
    def __init__(self, v=0): self.v = v
    def get(self): return self.v
    def advance(self, v): self.v = max(self.v, v)
class FileAnchor:
    """a counter in a separate file, synced on every advance: stands in for a monotonic counter outside the store's medium"""
    def __init__(self, path): self.path = path
    def get(self):
        try: return struct.unpack("<Q", open(self.path, "rb").read(8))[0]
        except (FileNotFoundError, struct.error): return 0
    def advance(self, v):
        if v <= self.get(): return
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600); os.pwrite(fd, struct.pack("<Q", v), 0); os.fsync(fd); os.close(fd)

def _ck(b): return hashlib.sha3_256(b).digest()
def rice_encode(s, k=RICE_K):
    """same code as extract_bench.rice_encode: sign, k low bits (LSB first), unary high part, stop bit; bits packed MSB first"""
    bits = []
    for x in s:
        a = abs(x); bits.append(1 if x < 0 else 0); bits.extend((a >> j) & 1 for j in range(k)); bits.extend([0] * (a >> k)); bits.append(1)
    bits.extend([0] * (-len(bits) % 8)); n = int("".join(map(str, bits)), 2) if bits else 0
    return n.to_bytes(len(bits) // 8, "big")
def rice_decode(buf, n, k=RICE_K):
    """n coefficients from buf; returns None unless the code is well formed, uses exactly len(buf) bytes and the padding bits are 0"""
    bits = bin(int.from_bytes(buf, "big"))[2:].zfill(8 * len(buf)); p = 0; out = []
    try:
        for _ in range(n):
            sgn = bits[p]; a = int(bits[p + 1:p + 1 + k][::-1], 2); p += 1 + k; q = bits.index("1", p); a |= (q - p) << k; p = q + 1
            if sgn == "1" and a == 0: return None                    # "-0" is not produced by the encoder
            out.append(-a if sgn == "1" else a)
    except (ValueError, IndexError): return None
    if (p + 7) // 8 != len(buf) or "1" in bits[p:]: return None
    return out
def make_record(slot, pkh, s2):
    pay = rice_encode(s2)
    if len(pay) > PAY: raise PayloadOverflow("slot %d: Rice code of %d bytes exceeds %d" % (slot, len(pay), PAY))
    b = REC_MAGIC + struct.pack("<IB3x", slot, RICE_K) + pkh + struct.pack("<I", len(pay)) + pay + bytes(PAY - len(pay)) + bytes(112)
    assert len(b) == BLK - 32; return b + _ck(b)
def parse_record(b, slot, pkh, n):
    """s2 (list) of a live record; None if burnt or not a valid live record for (slot, pkh)"""
    if len(b) != BLK or b[:4] != REC_MAGIC or _ck(b[:-32]) != b[-32:]: return None
    s, k = struct.unpack("<IB", b[4:9]); ln = struct.unpack("<I", b[44:48])[0]
    if s != slot or k != RICE_K or b[9:12] != bytes(3) or b[12:44] != pkh or ln > PAY or any(b[48 + ln:BLK - 32]): return None
    return rice_decode(b[48:48 + ln], n)

class Store:
    def __init__(self, dev, n, anchor=None, hook=None): self.dev, self.n, self.anchor, self.hook = dev, n, anchor, hook; self.S = self.pkh = None; self._opened = False
    def _cp(self, name):
        if self.hook: self.hook(name, self)
    # ---- header ----
    def _hdr_bytes(self, seq, epoch, intent):
        b = HDR_MAGIC + struct.pack("<QQI", seq, epoch, self.S) + self.pkh + struct.pack("<B4I", 1 if intent else 0, *(intent or [0] * 4))
        b += bytes(BLK - 32 - len(b)); return b + _ck(b)
    def _read_hdr(self):
        best = None
        for c in range(NHDR):
            b = self.dev.pread(BLK, c * BLK)
            if b[:8] != HDR_MAGIC or _ck(b[:-32]) != b[-32:]: continue
            seq, epoch, S = struct.unpack("<QQI", b[8:28]); fl, *sl = struct.unpack("<B4I", b[60:77])
            if best is None or seq > best["seq"]: best = {"seq": seq, "epoch": epoch, "S": S, "pkh": b[28:60], "intent": sl if fl else None, "copy": c}
        if best is None: raise HeaderCorrupt("no valid header copy")
        return best
    def _write_hdr(self, h, epoch, intent):
        c = 1 - h["copy"]; self.dev.pwrite(self._hdr_bytes(h["seq"] + 1, epoch, intent), c * BLK)
        return {"seq": h["seq"] + 1, "epoch": epoch, "S": self.S, "pkh": self.pkh, "intent": intent, "copy": c}
    # ---- creation ----
    @classmethod
    def create(cls, dev, n, S, pkh):
        st = cls(dev, n); st.S, st.pkh = S, pkh
        dev.pwrite(st._hdr_bytes(1, 0, None), 0); dev.pwrite(st._hdr_bytes(0, 0, None), BLK); dev.pwrite(bytes(BLK), (NHDR + S - 1) * BLK); return st
    def put(self, slot, s2):
        if self._opened: raise StoreError("put() is for pool generation only: an opened store never gains a live record")
        self.dev.pwrite(make_record(slot, self.pkh, s2), (NHDR + slot) * BLK)       # PayloadOverflow before any write
    def finish(self): self.dev.sync()
    # ---- use ----
    @classmethod
    def open(cls, dev, n, pkh, anchor=None, hook=None):
        st = cls(dev, n, anchor, hook); st._opened = True; dev.lock()                # header, anchor check, recovery and anchor advance all under the lock (E5)
        try:
            h = st._read_hdr(); st.S = h["S"]
            if h["pkh"] != pkh: raise WrongKey("store belongs to another public key")
            st.pkh = pkh
            if anchor is not None and h["epoch"] < anchor.get(): raise RollbackDetected("store epoch %d < anchor %d" % (h["epoch"], anchor.get()))
            h = st._recover(h)
            if anchor is not None: anchor.advance(h["epoch"])
        finally: dev.unlock()
        return st
    def _zero(self, slots, cp=None):
        for k, i in enumerate(slots):
            self.dev.pwrite(bytes(BLK), (NHDR + i) * BLK)
            if cp: self._cp("%s %d" % (cp, k + 1))
    def _recover(self, h):
        if h["intent"]:
            self._zero(h["intent"]); self.dev.sync(); h = self._write_hdr(h, h["epoch"], None); self.dev.sync()
        return h
    def alive(self, slot): return parse_record(self.dev.pread(BLK, (NHDR + slot) * BLK), slot, self.pkh, self.n) is not None
    def is_zero(self, slot): return self.dev.pread(BLK, (NHDR + slot) * BLK) == bytes(BLK)
    def burn_and_take(self, slots):
        assert len(set(slots)) == len(slots) and all(0 <= i < self.S for i in slots) and 1 <= len(slots) <= 4
        self.dev.lock()
        try:
            h = self._recover(self._read_hdr())
            if self.anchor is not None and h["epoch"] < self.anchor.get(): raise RollbackDetected("store epoch %d < anchor %d" % (h["epoch"], self.anchor.get()))
            keys = [parse_record(self.dev.pread(BLK, (NHDR + i) * BLK), i, self.pkh, self.n) for i in slots]
            self._cp("before intent")
            h = self._write_hdr(h, h["epoch"] + 1, list(slots) + [slots[0]] * (4 - len(slots))); self._cp("intent written"); self.dev.sync(); self._cp("intent synced")
            self._zero(slots, "zeroed"); self.dev.sync(); self._cp("zeros synced")
            h = self._write_hdr(h, h["epoch"], None); self._cp("clear written"); self.dev.sync(); self._cp("clear synced")
            if self.anchor is not None: self.anchor.advance(h["epoch"])
            self._cp("anchor advanced")
            return keys
        finally: self.dev.unlock()

def decapsulate(store, ct, on_release=None):
    """K (32 bytes) or None.  A string that is not 6,688 bytes long is rejected with NO state change.  Every 6,688-byte string burns
    the four slots it names, whether or not the tag matches.  K is computed only after burn_and_take has returned."""
    import c2_scheme as sc
    p = sc.parse(ct)
    if p is None: return None
    S = sc.slots(p[0], store.pkh, store.S); keys = store.burn_and_take(S); store._cp("before release")
    K, j = sc.trial(store.pkh, ct, keys); del keys
    if on_release: on_release(S, j)
    return K
