#!/usr/bin/env python3
"""Reader finding E1 (P4): two users of ONE Store handle on a real file.  flock belongs to the open file description, so it does
not exclude two threads sharing a descriptor, nor a parent and a forked child.  Prints, per case, how many live keys each caller got
for the same four slots (required: 4 and 0).  No lattice code needed: records hold a synthetic key.
usage: python3 c2_lock_test.py"""
import os, sys, json, tempfile, threading, shutil
import c2_store as cs
N = 2048; S = 16; pkh = bytes(32); key = [(-1) ** i * (i % 5000) for i in range(N)]; slots = [1, 5, 9, 13]
tmp = tempfile.mkdtemp(prefix="c2l_", dir=os.path.expanduser("~")); path = os.path.join(tmp, "s.bin"); res = {}
def make():
    if os.path.exists(path): os.remove(path)
    d = cs.RealFile(path, create=True); st = cs.Store.create(d, N, S, pkh)
    for i in range(S): st.put(i, key)
    st.finish(); d.close()
def live(keys): return sum(k is not None for k in keys)
def gate():
    """hook that makes the first caller wait inside burn_and_take, after reading the records, until the second has had its chance"""
    ev = threading.Event(); first = [True]
    def hook(name, st):
        if name == "before intent" and first[0]: first[0] = False; ev.wait(1.0)
    return hook, ev
# A: two threads, one Store
make(); hook, ev = gate(); st = cs.Store.open(cs.RealFile(path), N, pkh, None, hook); got = []
th = [threading.Thread(target=lambda: got.append(live(st.burn_and_take(slots)))) for _ in range(2)]; [t.start() for t in th]; [t.join() for t in th]; st.dev.close()
res["two threads, one Store"] = sorted(got, reverse=True)
# B: two threads, one Store each (control)
make(); hook, ev = gate(); sts = [cs.Store.open(cs.RealFile(path), N, pkh, None, hook) for _ in range(2)]; got = []
th = [threading.Thread(target=lambda s=s: got.append(live(s.burn_and_take(slots)))) for s in sts]; [t.start() for t in th]; [t.join() for t in th]
res["two threads, one Store each"] = sorted(got, reverse=True)
# C: parent and forked child, Store opened before the fork
make(); hook, ev = gate(); st = cs.Store.open(cs.RealFile(path), N, pkh, None, hook); r, w = os.pipe(); pid = os.fork()
if pid == 0:
    os.close(r); n = live(st.burn_and_take(slots)); os.write(w, bytes([n])); os._exit(0)
os.close(w); import time; time.sleep(0.2); n1 = live(st.burn_and_take(slots)); n2 = os.read(r, 1)[0]; os.waitpid(pid, 0)
res["parent and forked child, Store opened before fork"] = sorted([n1, n2], reverse=True)
# D: put() on an opened store; E: one flipped bit in header copy 0 of a fresh store
make(); st = cs.Store.open(cs.RealFile(path), N, pkh); st.burn_and_take(slots)
try: st.put(1, key); res["put() on an opened store"] = "accepted; slot alive again: %s" % st.alive(1)
except cs.StoreError as e: res["put() on an opened store"] = "StoreError"
st.dev.close(); make(); b = bytearray(open(path, "rb").read()); b[100] ^= 1; open(path, "wb").write(b)
try: st = cs.Store.open(cs.RealFile(path), N, pkh); res["fresh store, one bit of header copy 0 flipped"] = "opens; live slots %d" % sum(st.alive(i) for i in range(S))
except cs.HeaderCorrupt: res["fresh store, one bit of header copy 0 flipped"] = "HeaderCorrupt"
shutil.rmtree(tmp); print(json.dumps(res, indent=1))
