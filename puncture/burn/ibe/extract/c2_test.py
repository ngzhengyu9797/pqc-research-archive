#!/usr/bin/env python3
"""Functional tests of the configuration 2 prototype (c2_scheme.py, c2_store.py).  PILOT4_N2048.md section 5.
Finite functional evidence under SIMULATED deletion on one test pool.  No statement about the failure tail, hardness, CCA security,
constant time or physical erasure.
usage: FALCON_PY=... SETUP_N=2048 Q2048=16760833 KEYDIR2048=dir python3 c2_test.py [S] [master key pickle name]
       ... python3 c2_test.py --child path anchor pkh_hex ct_hex crash_point      (internal: one decapsulation in a child process)"""
import sys, os, json, pickle, time, hashlib, itertools, struct, subprocess, tempfile, threading
a_ = sys.argv[:]; sys.argv = sys.argv[:1]
import setup_v1 as v1
import numpy as np, extract_e1 as e1
import c2_scheme as sc, c2_store as cs
from setup_v1 import eb, rc, N, Q
here = os.path.dirname(os.path.abspath(__file__))
if len(a_) > 1 and a_[1] == "--child":
    path, anchor, pkh, ct, point = a_[2], a_[3], bytes.fromhex(a_[4]), bytes.fromhex(open(a_[5]).read()), a_[6]
    def hook(name, st):
        if name == point: os._exit(77)                         # the process dies here: no cleanup, no further writes
    st = cs.Store.open(cs.RealFile(path), N, pkh, cs.FileAnchor(anchor) if anchor != "-" else None, hook if point != "-" else None)
    K = cs.decapsulate(st, ct); print("K " + (K.hex() if K else "none")); sys.exit(0)
S = int(a_[1]) if len(a_) > 1 else 64; kname = a_[2] if len(a_) > 2 else "first_2026121601"; KD = os.environ["KEYDIR"]
res = {"N": N, "q": Q, "du, dv, rep": [sc.DU, sc.DV, sc.REP], "ciphertext bytes": sc.CTB, "pool slots S (test pool)": S, "master key": kname, "setup": v1.SETUP_VERSION, "encoding": sc.LBL.decode()}
# ---------- pool: master key -> setup v1 -> S identity keys (E-1/C-1) ----------
pp = os.path.join(KD, "c2_pool_%s_%d.pickle" % (kname, S))
if os.path.exists(pp): h, pool, cert, tgen = pickle.load(open(pp, "rb"))
else:
    key = pickle.load(open(os.path.join(KD, kname + ".pickle"), "rb")); st = v1.setup(key[:4]); h = [int(x) for x in eb.negmul(st["g"], eb.polyinv(st["f"]))]; pool = []; t = time.perf_counter()
    for i in range(S):
        c = eb.hid(i); s1, s2 = e1.extract(st, c)[:2]; assert not any((x + y - w) % Q for x, y, w in zip(s1, rc.exmul(s2, h), c)); pool.append([int(x) for x in s2])
    tgen = time.perf_counter() - t; cert = st["cert"]; pickle.dump((h, pool, cert, tgen), open(pp, "wb"))
pk = sc.PublicKey(h, S); res["master key certificate"] = cert; res["pool extraction s"] = tgen
lens = [len(cs.rice_encode(s)) for s in pool]; assert all(cs.rice_encode(s) == eb.rice_encode(s, 12) and cs.rice_decode(cs.rice_encode(s), N) == s for s in pool[:8])
res["Rice k=12 payload bytes: min, mean, max (cap 3904)"] = [min(lens), sum(lens) / len(lens), max(lens)]
def build(dev):
    st = cs.Store.create(dev, N, S, pk.pkh)
    for i, s in enumerate(pool): st.put(i, s)
    st.finish(); return st
d0 = cs.SimDisk(); build(d0); IMG = bytes(d0.durable); res["store bytes"] = len(IMG); assert len(IMG) == (2 + S) * 4096
def fresh(anchor=None, hook=None, image=IMG):
    d = cs.SimDisk(image); return d, cs.Store.open(d, N, pk.pkh, anchor, hook)
def coins(tag, i): return hashlib.sha3_256(b"c2_test %s %d" % (tag.encode(), i)).digest()
def zero4(st, Sl): return [st.is_zero(i) for i in Sl]
T = {}
# ---------- 1. round trip, replay ----------
t = time.perf_counter(); cts = [sc.enc(pk, coins("rt", i)) for i in range(4)]; tenc = (time.perf_counter() - t) / 4; ok = True; rep = True; burnt = True; tdec = 0
for ct, K, Sl in cts:
    d, st = fresh(); t = time.perf_counter(); K1 = cs.decapsulate(st, ct); tdec += time.perf_counter() - t; ok &= K1 == K; burnt &= all(zero4(st, Sl)); rep &= cs.decapsulate(st, ct) is None
    ok &= len(ct) == sc.CTB and len(set(Sl)) == 4
T["1 round trip (4 ciphertexts, fresh store each)"] = {"K recovered": ok, "four records zero afterwards": burnt, "same ciphertext again: rejected": rep, "enc s (Python)": tenc, "dec s (Python, simulated disk)": tdec / 4}
# ---------- 2. all 16 survival patterns, 4 ciphertexts ----------
pat = {"cases": 0, "K iff a slot was alive": True, "matching slot = first alive": True, "four records zero afterwards": True, "replay rejected": True}
for ct, K, Sl in cts:
    for mask in range(16):
        d, st = fresh(); dead = [Sl[j] for j in range(4) if mask >> j & 1]
        if dead: st.burn_and_take(dead)
        got = []; K1 = cs.decapsulate(st, ct, on_release=lambda s, j: got.append(j)); first = next((j for j in range(4) if not mask >> j & 1), None)
        pat["cases"] += 1; pat["K iff a slot was alive"] &= (K1 == K) if mask != 15 else (K1 is None); pat["matching slot = first alive"] &= got == [first]
        pat["four records zero afterwards"] &= all(zero4(st, Sl)); pat["replay rejected"] &= cs.decapsulate(st, ct) is None
T["2 survival patterns (16 patterns x 4 ciphertexts; slots pre-burnt through the store)"] = pat
# ---------- 3. a stream of messages on one store ----------
d, st = fresh(); live = set(range(S)); seq = {"messages": 0, "recovered": 0, "rejected with all four slots spent": 0, "outcome as predicted from the live set": True, "K correct whenever recovered": True, "by number of live slots among the four": {}}
for i in range(3 * S):
    ct, K, Sl = sc.enc(pk, coins("stream", i)); nl = len(live & set(Sl)); K1 = cs.decapsulate(st, ct); live -= set(Sl); seq["messages"] += 1
    seq["by number of live slots among the four"][str(nl)] = seq["by number of live slots among the four"].get(str(nl), 0) + 1
    seq["outcome as predicted from the live set"] &= (K1 is not None) == (nl > 0); seq["K correct whenever recovered"] &= K1 in (None, K)
    seq["recovered"] += K1 is not None; seq["rejected with all four slots spent"] += K1 is None
seq["live slots at the end"] = len(live); seq["store agrees with the model on every slot"] = all(st.alive(i) == (i in live) and (st.is_zero(i) or i in live) for i in range(S))
T["3 message stream on one store (later messages through surviving slots)"] = seq
# ---------- 4. malformed ciphertexts ----------
ct, K, Sl = cts[0]; mal = {}
d, st = fresh(); r = [cs.decapsulate(st, x) for x in (b"", ct[:-1], ct + b"\x00", ct[:100])]
mal["wrong length (0, 6687, 6689, 100 bytes)"] = {"all rejected": all(x is None for x in r), "store image unchanged, no sync": bytes(d.view()) == IMG and d.syncs == 0, "original still decrypts": cs.decapsulate(st, ct) == K}
def flip(b, pos): return b[:pos] + bytes([b[pos] ^ 1]) + b[pos + 1:]
d, st = fresh(); x = flip(ct, sc.CTB - 1); mal["tag bit flipped"] = {"rejected": cs.decapsulate(st, x) is None, "same four slots": sc.slots(x[:sc.UB], pk.pkh, S) == Sl, "four records zero": all(zero4(st, Sl)), "original afterwards": "rejected" if cs.decapsulate(st, ct) is None else "decrypts"}
for j in range(4):
    d, st = fresh(); x = flip(ct, sc.UB + j * sc.VB + 5); mal["v_%d bit flipped" % (j + 1)] = {"rejected": cs.decapsulate(st, x) is None, "four records zero": all(zero4(st, Sl)), "original afterwards": "rejected" if cs.decapsulate(st, ct) is None else "decrypts"}
d, st = fresh(); x = flip(ct, 1000); S2 = sc.slots(x[:sc.UB], pk.pkh, S)
mal["u bit flipped"] = {"rejected": cs.decapsulate(st, x) is None, "slots named by the altered u": S2, "original's slots": Sl, "common slots": len(set(S2) & set(Sl)), "altered slots zero": all(zero4(st, S2)), "original afterwards": "rejected" if cs.decapsulate(st, ct) is None else "decrypts"}
for name, x in (("all-zero 6,688 bytes", bytes(sc.CTB)), ("all-0xFF 6,688 bytes (every u word >= q)", b"\xff" * sc.CTB), ("SHAKE-random 6,688 bytes", hashlib.shake_256(b"c2_test junk").digest(sc.CTB))):
    d, st = fresh(); S2 = sc.slots(x[:sc.UB], pk.pkh, S); mal[name] = {"rejected": cs.decapsulate(st, x) is None, "its four slots zero": all(zero4(st, S2)), "other slots untouched": all(st.alive(i) for i in range(S) if i not in S2)}
d, st = fresh(); bad = bytearray(d.durable); off = (2 + Sl[0]) * 4096 + 500; bad[off] ^= 1; d2, st2 = fresh(image=bytes(bad)); got = []
K1 = cs.decapsulate(st2, ct, on_release=lambda s, j: got.append(j)); mal["stored record of slot S_1 corrupted (one bit)"] = {"record counted as not alive": got == [1], "K recovered through S_2": K1 == K, "corrupted record zeroed": st2.is_zero(Sl[0])}
pk2 = sc.PublicKey(h, 2 * S); ctx = sc.enc(pk2, coins("rt", 0))[0]; d, st = fresh(); mal["ciphertext made for another pool size (other pkh)"] = {"rejected": cs.decapsulate(st, ctx) is None}
try: cs.Store.open(cs.SimDisk(IMG), N, pk2.pkh); mal["store opened with another pkh"] = "opened"
except cs.WrongKey: mal["store opened with another pkh"] = "WrongKey"
T["4 malformed ciphertexts and records"] = mal
# ---------- 5. fixed-size payload overflow ----------
big = [20000] * N; ov = {"synthetic key (all coefficients 20000): Rice bytes": len(cs.rice_encode(big))}
dd = cs.SimDisk(); st = cs.Store.create(dd, N, S, pk.pkh)
try: st.put(3, big); ov["put"] = "accepted"
except cs.PayloadOverflow: ov["put"] = "PayloadOverflow"
st.finish(); st = cs.Store.open(dd, N, pk.pkh); ov["slot left burnt (zero record, not alive)"] = st.is_zero(3) and not st.alive(3)
edge = [0] * N; edge[0] = 4096 * (8 * 3904 - 14 * N); ov["key of exactly 3,904 bytes accepted and read back"] = len(cs.rice_encode(edge)) == 3904 and cs.parse_record(cs.make_record(0, pk.pkh, edge), 0, pk.pkh, N) == edge
T["5 payload overflow"] = ov
# ---------- 6. crashes (simulated disk: unsynced writes dropped / kept / partly kept) ----------
POINTS = ["before intent", "intent written", "intent synced", "zeroed 1", "zeroed 2", "zeroed 3", "zeroed 4", "zeros synced", "clear written", "clear synced", "anchor advanced", "before release"]
cr = {"cases": 0, "K released in a crashed run": 0, "after recovery: four records all zero or all alive": True, "all alive only if the crash preceded the intent sync (or the intent write was lost)": True,
      "burnt -> replay rejected; unchanged -> ciphertext still decrypts": True, "rows": {}}
ct, K, Sl = cts[1]
for point in POINTS:
    for mode in ("drop", "keep", ("prefix", 1), ("prefix", 2)):
        def hook(name, st, point=point):
            if name == point: raise cs.SimulatedCrash(name)
        an = cs.MemAnchor(); d, st = fresh(an, hook); rel = None
        try: rel = cs.decapsulate(st, ct)
        except cs.SimulatedCrash: pass
        d.crash(mode); d._l = threading.Lock()                         # the process is gone: its lock with it
        st = cs.Store.open(d, N, pk.pkh, an); z = zero4(st, Sl); al = [st.alive(i) for i in Sl]; cr["cases"] += 1; cr["K released in a crashed run"] += rel is not None
        state = "burnt" if all(z) else "unchanged" if all(al) else "MIXED"; cr["after recovery: four records all zero or all alive"] &= state != "MIXED"
        if state == "unchanged": cr["all alive only if the crash preceded the intent sync (or the intent write was lost)"] &= point in ("before intent", "intent written")
        K1 = cs.decapsulate(st, ct); cr["burnt -> replay rejected; unchanged -> ciphertext still decrypts"] &= (K1 is None) if state == "burnt" else (K1 == K)
        cr["rows"]["%s / %s" % (point, mode if isinstance(mode, str) else "first %d unsynced writes kept" % mode[1])] = state
# invariant at the instant of release: the DURABLE image (unsynced writes excluded) already has the four records zero
seen = []
def hook(name, st):
    if name == "before release": seen.append(all(bytes(st.dev.durable[(2 + i) * 4096:(3 + i) * 4096]) == bytes(4096) for i in Sl) and not st.dev.pending)
d, st = fresh(None, hook); cs.decapsulate(st, ct); cr["at release: durable image has the four records zero and nothing unsynced"] = seen == [True]; cr["syncs per decapsulation"] = d.syncs
T["6 crashes, simulated disk (12 points x 4 loss modes)"] = cr
# ---------- 7. crashes and overlap with real processes on a real file ----------
tmp = tempfile.mkdtemp(prefix="c2_", dir=os.path.expanduser("~")); path = os.path.join(tmp, "store.bin"); anch = os.path.join(tmp, "anchor.bin"); ctf = os.path.join(tmp, "ct.hex")
def reset():
    open(path, "wb").write(IMG)
    if os.path.exists(anch): os.remove(anch)
def child(ct, point="-", anchor=True):
    open(ctf, "w").write(ct.hex()); env = dict(os.environ)
    return subprocess.Popen([sys.executable, os.path.join(here, "c2_test.py"), "--child", path, anch if anchor else "-", pk.pkh.hex(), ctf, point], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
def ropen(): return cs.Store.open(cs.RealFile(path), N, pk.pkh, cs.FileAnchor(anch))
rk = {"rows": {}, "all as required": True}
for point in POINTS:
    reset(); p = child(ct, point); out = p.communicate()[0].decode(); st = ropen(); z = zero4(st, Sl); al = [st.alive(i) for i in Sl]
    state = "burnt" if all(z) else "unchanged" if all(al) else "MIXED"; K1 = cs.decapsulate(st, ct); st.dev.close()
    good = p.returncode == 77 and "K " not in out and state != "MIXED" and ((K1 is None) if state == "burnt" else (K1 == K)) and (state == "burnt" or point in ("before intent", "intent written"))
    rk["rows"][point] = [state, "exit %d" % p.returncode]; rk["all as required"] &= good
T["7a process killed at each point, real file (os._exit; page cache survives, so this is the 'keep' mode)"] = rk
ovl = {}
reset(); ps = [child(ct) for _ in range(8)]; outs = [p.communicate() for p in ps]; ks = [o[0].decode().strip() for o in outs]
ovl["8 processes, same ciphertext"] = {"exit codes": sorted(p.returncode for p in ps), "K released by": ks.count("K " + K.hex()), "rejected by": ks.count("K none"), "stderr": [o[1].decode()[-200:] for o in outs if o[1]][:1]}
# two different ciphertexts sharing exactly one slot (found by searching coins), decapsulated concurrently
i = 0; seen_s = {}; pair = None
while pair is None:
    c = sc.enc(pk, coins("ovl", i)); i += 1
    for o in seen_s.values():
        if len(set(o[2]) & set(c[2])) == 1: pair = (o, c); break
    seen_s[i] = c
rounds = 0; both = 0
for _ in range(6):
    reset(); files = []
    for k, c in enumerate(pair):
        f = os.path.join(tmp, "ct%d.hex" % k); open(f, "w").write(c[0].hex()); files.append(f)
    ps = [subprocess.Popen([sys.executable, os.path.join(here, "c2_test.py"), "--child", path, anch, pk.pkh.hex(), f, "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) for f in files]
    ks = [p.communicate()[0].decode().strip() for p in ps]; rounds += 1; both += ks == ["K " + pair[0][1].hex(), "K " + pair[1][1].hex()]
    st = ropen(); assert all(st.is_zero(s) for c in pair for s in c[2]); st.dev.close()
ovl["2 processes, two ciphertexts sharing one slot"] = {"slots": [pair[0][2], pair[1][2]], "rounds": rounds, "both keys recovered": both}
# threads on one simulated disk, each with its own Store object
d = cs.SimDisk(IMG); got = []
def worker(): got.append(cs.decapsulate(cs.Store.open(d, N, pk.pkh), ct))
th = [threading.Thread(target=worker) for _ in range(8)]; [t.start() for t in th]; [t.join() for t in th]
ovl["8 threads, same ciphertext, simulated disk"] = {"K released by": sum(x == K for x in got), "rejected by": sum(x is None for x in got)}
T["7b overlapping decapsulations"] = ovl
# ---------- 8. rollback ----------
rb = {}
reset(); st = ropen(); K1 = cs.decapsulate(st, ct); st.dev.close(); after = open(path, "rb").read(); an_after = open(anch, "rb").read()
open(path, "wb").write(IMG)                                                                # the store file is restored to its pre-burn image; the anchor is not
try: ropen(); rb["store restored, anchor kept"] = "opened"
except cs.RollbackDetected as e: rb["store restored, anchor kept"] = "RollbackDetected (%s)" % e
os.remove(anch); st = ropen(); rb["store AND anchor restored: original ciphertext"] = "decrypts again" if cs.decapsulate(st, ct) == K else "rejected"; st.dev.close()
open(path, "wb").write(IMG); st = cs.Store.open(cs.RealFile(path), N, pk.pkh); rb["store restored, no anchor configured: original ciphertext"] = "decrypts again" if cs.decapsulate(st, ct) == K else "rejected"; st.dev.close()
rb["first decapsulation recovered K"] = K1 == K
# residue: the pre-burn image is the 'old copy' a storage stack may retain; the burnt file itself holds no payload byte of the four slots
rb["burnt file: the four records are zero"] = all(after[(2 + i) * 4096:(3 + i) * 4096] == bytes(4096) for i in Sl)
T["8 rollback"] = rb
# ---------- 9. cost of the burn on this machine (real file, fsync) ----------
tb = []; reset(); st = ropen()
for i in range(12):
    c = sc.enc(pk, coins("time", i)); t = time.perf_counter(); st.burn_and_take(c[2]); tb.append(time.perf_counter() - t)
st.dev.close(); T["9 burn_and_take on a real file (ext4, this VM): seconds, median / max of 12"] = [sorted(tb)[6], max(tb)]
import shutil; shutil.rmtree(tmp)
res["tests"] = T; json.dump(res, open(os.path.join(here, "c2_test_S%d.json" % S), "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str))
