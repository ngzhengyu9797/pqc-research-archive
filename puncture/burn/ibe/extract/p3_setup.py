#!/usr/bin/env python3
"""N = 2048 pilot P3 (PILOT3_N2048.md).  Exploratory; nothing is adopted.
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p3_setup.py equiv name     stored key $KEYDIR/name.pickle (f, g, F, G, ...):
           setup with the pinned cabs_hi and with the P3 one; outcome classes and full certificate reports compared
       FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p3_setup.py first seed [n_ids]
           ONE candidate: rng = default_rng(seed); the P2 generator runs until its first candidate reaches setup; setup is run
           ONCE on it and its outcome is recorded whatever it is (no redraw).  If certified: n_ids extractions (default 4)
           with the exact preimage check."""
import sys, os, json, time, pickle
a = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p3 as p3, n2048_p2, n2048
import numpy as np
import extract_e1 as e1, ref_compare as rc, tree_cert as tc, centre_cert as cc
from n2048 import eb
mode = a[1]; N, Q = eb.N, eb.Q
assert rc.keygen is n2048.keygen_bounded and (rc.N, rc.Q, tc.N, cc.N, e1.N) == (N, Q, N, N, N) and n2048.EXACT_DEGREES == n2048_p2.ALL_DEGREES
res = {"mode": mode, "N": N, "q": Q, "eta": eb.SIGMIN, "generator": "P2 (exact reduction at every degree)", "setup": "P3 (n2048_p3: cabs_hi, classify)"}
def reports(key):
    f, g, F, G = [list(map(int, p)) for p in key[:4]]
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]; T = e1.ffldl_fft([[e1.fft(p) for p in row] for row in e1.gram(B)])
    r2 = tc.run(-1, key=key, T=T); r3 = cc.certify(-1, key=key, T64=T)
    for r in (r2, r3):
        for k in [k for k in r if "second" in k or k in ("pinned", "time", "seed")]: r.pop(k)
    return r2, r3
if mode == "equiv":
    key = pickle.load(open(os.path.join(os.environ["KEYDIR"], a[2] + ".pickle"), "rb")); res["key"] = a[2]; out = {}
    for name, on in (("pinned cabs_hi", False), ("P3 cabs_hi", True)):
        p3.patch(on); st, rec = p3.classify(key); out[name] = rec
        if st is not None: out[name]["reports"] = json.loads(json.dumps(reports(key), default=str))
    p3.patch(); res.update(out); res["identical records (class, verdicts, every reported number)"] = out["pinned cabs_hi"] == out["P3 cabs_hi"]
    tag = "equiv_" + a[2]
else:
    seed = int(a[2]); nid = int(a[3]) if len(a) > 3 else 4; rng = np.random.default_rng(seed); log = []; t = time.perf_counter()
    f, g, F, G, tries = n2048.keygen_bounded(rng, log); kg = time.perf_counter() - t; key = (f, g, F, G)
    t = time.perf_counter(); st, rec = p3.classify(key, seed); rec["setup_s"] = time.perf_counter() - t
    res.update({"seed": seed, "proposal reasons, in order": log, "proposals": tries, "keygen_s": kg, "first setup outcome": rec})
    h = [int(x) for x in eb.negmul(g, eb.polyinv(f))]; pickle.dump((f, g, F, G, h, tries), open(os.path.join(os.environ["KEYDIR"], "first_%d.pickle" % seed), "wb"))
    if st is not None:
        ok = True
        for i in range(nid):
            c = eb.hid(i); s1, s2 = e1.extract(st, c)[:2]
            ok &= not any((x + y - w) % Q for x, y, w in zip(s1, rc.exmul(s2, h), c))
        res["extract"] = {"ids": nid, "preimage_relation_all (exact integers)": bool(ok)}
    tag = "first_%d" % seed
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "p3_%s_q%d_%s.json" % (mode, Q, tag.split("_", 1)[1]))
json.dump(res, open(p, "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str)[:6000])
