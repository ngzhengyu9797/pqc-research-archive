#!/usr/bin/env python3
"""P4 tests of the common setup v1 (setup_v1.py) against the pinned programs.  Exploratory.
usage: FALCON_PY=... SETUP_N=1024|2048 [Q2048=q] KEYDIR[2048]=dir python3 p4_setup_test.py MODE ...
  equiv name       stored key name.pickle: pinned setup (N = 2048: with the P3 cabs_hi) and v1; classes and every reported number compared
  fixture          N = 1024 only: f = 2047 + x^2, g = 2048 + x^2, F = -2046 - x^2 - 2x^4, G = 2047 - 3x^2 - 2x^4 (proposed by Astra)
  sites name       synthetic faults on a certified stored key, one per raise site of the pinned files, plus an injected unrelated
                   ValueError, a sheared key and f = g = 0.  For each: what the pinned programs raise and where, how the P3 classifier
                   (N = 2048) labels it, and how v1 labels it."""
import sys, os, json, pickle, traceback
a = sys.argv[:]; sys.argv = sys.argv[:1]
import setup_v1 as v1
from setup_v1 import tcv, ccv, N, Q, rc, eb
import tree_cert as tc, centre_cert as cc, extract_e1 as e1
from mpmath import iv
p3 = None
if N == 2048: import n2048_p3 as p3
mode = a[1]; res = {"mode": mode, "N": N, "q": Q, "setup": v1.SETUP_VERSION, "sources sha256": v1.SOURCES}
KD = os.environ.get("KEYDIR2048" if N == 2048 else "KEYDIR", os.path.expanduser("~/ibe_keys"))
def strip(r):
    r = dict(r)
    for k in [k for k in r if "second" in k or k in ("time", "seed")]: r.pop(k)
    return json.loads(json.dumps(r, default=str))
def pinned(key):
    """outcome of the pinned programs (extract_e1.setup on tree_cert / centre_cert; at N = 2048 with the P3 cabs_hi)"""
    try: st = e1.setup(key); return {"returned": True, "cert": st["cert"]}
    except Exception as e:
        fs = [f for f in traceback.extract_tb(e.__traceback__) if os.path.basename(f.filename) in ("tree_cert.py", "centre_cert.py", "extract_e1.py")]
        return {"returned": False, "exception": type(e).__module__ + "." + type(e).__name__, "is a ValueError": isinstance(e, ValueError),
                "where": "%s:%d" % (os.path.basename(fs[-1].filename), fs[-1].lineno) if fs else None, "message": str(e)[:160]}
def both(key, with_p3=True):
    o = {"pinned programs": pinned(key)}
    if p3 and with_p3: o["P3 classifier"] = p3.classify(key)[1]["class"]
    st, rec = v1.classify(key); o["v1"] = rec
    return o, st
def load(name): return pickle.load(open(os.path.join(KD, name + ".pickle"), "rb"))[:4]
if mode == "equiv":
    key = load(a[2]); res["key"] = a[2]; o, st = both(key); res.update(o)
    f, g, F, G = [list(map(int, p)) for p in key]; B = [[g, [-x for x in f]], [G, [-x for x in F]]]; T = e1.ffldl_fft([[e1.fft(p) for p in row] for row in e1.gram(B)])
    try: r = [strip(tc.run(-1, key=key, T=T)), strip(cc.certify(-1, key=key, T64=T))]
    except Exception as e: r = "pinned programs raised " + type(e).__name__
    rv = [strip(x) for x in st["reports"]] if st else None
    res["identical reports (every number of tree_cert and centre_cert, incl. the 'pinned' target mode)"] = r == rv
    res["same verdicts"] = (o["pinned programs"].get("cert") == (o["v1"].get("cert")))
    tag = a[2]
elif mode == "fixture":
    assert (N, Q) == (1024, 8380417)
    def P(d): return [d.get(i, 0) for i in range(N)]
    key = (P({0: 2047, 2: 1}), P({0: 2048, 2: 1}), P({0: -2046, 2: -1, 4: -2}), P({0: 2047, 2: -3, 4: -2}))
    z = [x - y for x, y in zip(rc.exmul(key[0], key[3]), rc.exmul(key[1], key[2]))]; res["fG-gF=q (exact)"] = z == [Q] + [0] * (N - 1)
    o, st = both(key); res.update(o); tag = "f2047"
    if st:
        h = [int(x) for x in eb.negmul(key[1], eb.polyinv(key[0]))]; ok = True
        for i in range(4):
            c = eb.hid(i); s1, s2 = e1.extract(st, c)[:2]; ok &= not any((x + y - w) % Q for x, y, w in zip(s1, rc.exmul(s2, h), c))
        res["4 extractions, exact preimage relation"] = bool(ok)
else:
    key = load(a[2]); res["key"] = a[2]; tests = {}; tag = a[2]
    class Patch:
        """temporarily replace attribute `name` in the pinned module and in its v1 copy by make(original)"""
        def __init__(s, mods, name, make): s.mods, s.name, s.make = mods, name, make
        def __enter__(s): s.old = [getattr(m, s.name) for m in s.mods]; [setattr(m, s.name, s.make(o)) for m, o in zip(s.mods, s.old)]
        def __exit__(s, *x): [setattr(m, s.name, o) for m, o in zip(s.mods, s.old)]
    def leaf_fault(lo):
        def make(orig):
            def tree_(d00, g10, d11, R, leaves, first=True):
                r = orig(d00, g10, d11, R, leaves, first)
                if first: leaves[3] = iv.mpf([lo, tc.HI(leaves[3])])
                return r
            return tree_
        return make
    def root_fault(what):
        def make(orig):
            depth = [0]
            def exact_tree(d00, g10, g11, R, T64):
                top = depth[0] == 0; depth[0] += 1
                try:
                    if top and what == "g11": g11 = [x * 0 for x in g11]          # D11 = -|G10|^2 / G00 < 0 at the root
                    nd = orig(d00, g10, g11, R, T64)
                finally: depth[0] -= 1
                if top and what == "leaf0": nd["leaves"][0][0] = iv.mpf([0, tc.HI(nd["leaves"][0][0])])
                return nd
            return exact_tree
        return make
    def bound_fault(orig):
        depth = [0]
        def bound(nd, *r):
            if depth[0] == 0: nd["leaves"][0][0] = iv.mpf([-1, tc.HI(nd["leaves"][0][0])])
            depth[0] += 1
            try: return orig(nd, *r)
            finally: depth[0] -= 1
        return bound
    class IvProxy:
        """mpmath's iv with sqrt raising an unrelated ValueError"""
        def __getattr__(s, k): return getattr(iv, k)
        def sqrt(s, x): raise ValueError("injected, unrelated to the key")
    proxy = IvProxy()
    tests["0 certified key, no fault"] = both(key)[0]
    tests["1a f = g = 0 (the binary64 tree construction divides by zero before any certificate program runs)"] = both(([0] * N, [0] * N, key[2], key[3]))[0]
    def w_fault(orig):
        depth = [0]; top = [0]
        def ifft_(f, R):
            t = depth[0] == 0; depth[0] += 1
            try: r = orig(f, R)
            finally: depth[0] -= 1
            if t:
                top[0] += 1
                if top[0] % 4 in (1, 2): r[5] = tc.C(iv.mpf([-1, 1]), iv.mpf([-1, 1]))      # enclosures of f(z_5), g(z_5) that contain 0
            return r
        return ifft_
    with Patch((tc, tcv), "ifft_", w_fault): tests["1 tree_cert.py:97   enclosures of f(z_5), g(z_5) containing 0 (injected)"] = both(key)[0]
    with Patch((tc, tcv), "tree_", leaf_fault(0)): tests["2 tree_cert.py:117  a leaf enclosure with lower endpoint 0 (injected)"] = both(key)[0]
    with Patch((tc, tcv), "tree_", leaf_fault(-1)): tests["3 tree_cert.py:128  a leaf enclosure with lower endpoint -1 (injected)"] = both(key)[0]
    with Patch((cc, ccv), "exact_tree", root_fault("g11")): tests["4 centre_cert.py:49  root G11 replaced by 0 (injected)"] = both(key)[0]
    with Patch((cc, ccv), "exact_tree", root_fault("leaf0")): tests["5 centre_cert.py:114 a leaf enclosure with lower endpoint 0 after exact_tree (injected)"] = both(key)[0]
    with Patch((cc, ccv), "bound", bound_fault): tests["6 centre_cert.py:74  a leaf enclosure with lower endpoint -1 on entry to bound (injected)"] = both(key)[0]
    with Patch((tc, tcv), "iv", lambda o: proxy): tests["7 unrelated ValueError injected into iv.sqrt at tree_cert.py:128"] = both(key)[0]
    with Patch((cc, ccv), "cdiff_hi", lambda o: (lambda z, x: (_ for _ in ()).throw(ValueError("injected, unrelated to the key")))): tests["8 unrelated ValueError injected into centre_cert.cdiff_hi"] = both(key)[0]
    sh = (key[0], key[1], [int(x) + 65536 * int(y) for x, y in zip(key[2], key[0])], [int(x) + 65536 * int(y) for x, y in zip(key[3], key[1])])
    tests["9 sheared key (F + 2^16 f, G + 2^16 g)"] = both(sh)[0]
    tests["10 certified key again, after all patches were removed"] = both(key)[0]
    res["tests"] = tests
    res["summary"] = {k: [v["pinned programs"].get("exception", "returned") + (" @ " + str(v["pinned programs"].get("where")) if not v["pinned programs"]["returned"] else ""),
                          v.get("P3 classifier"), v["v1"]["class"] + (": " + v["v1"]["site"] if "site" in v["v1"] else "")] for k, v in tests.items()}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "p4_setup", "p4_%s_N%d_q%d_%s.json" % (mode, N, Q, tag)); os.makedirs(os.path.dirname(p), exist_ok=True)
json.dump(res, open(p, "w"), indent=1, default=str); print(json.dumps(res.get("summary", res), indent=1, default=str)[:5000])
