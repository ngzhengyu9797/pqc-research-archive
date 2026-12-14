#!/usr/bin/env python3
"""Common setup, version v1 (PILOT4_N2048.md).  Exploratory; nothing is adopted.  One implementation for both dimensions:
    SETUP_N=1024  (default)  extract_bench as it is (N = 1024, q = 8380417), SIGMA_MODE=falcon
    SETUP_N=2048             n2048_p2 loader (N = 2048, q = $Q2048; P2 generator = P3 solver predicate, unchanged)
`import setup_v1` BEFORE any other module of this directory.  tree_cert.py, centre_cert.py and extract_e1.py are NOT
edited (row A and P1-P3 keep using them); v1 loads COPIES of the first two with the textual substitutions listed in
PATCHES (each must match exactly once; SOURCES records the sha256 of the files the substitutions were applied to).

What v1 changes relative to extract_e1.setup + tree_cert + centre_cert:
 (1) every place where the certificate needs an interval to be > 0 has an explicit check that raises PositivityRefusal
     (six raise sites of the pinned files: tree_cert.py:97, :117, :128, centre_cert.py:49, :74, :114; plus the root
     pivots w_j in centre_cert.certify).  A check only ever REFUSES: it is `all lower endpoints > 0`, evaluated before the
     pinned statement, and the pinned statement is otherwise unchanged.  So v1 certifies a key only if the pinned programs,
     with (2), return the same verdicts on it.
 (2) centre_cert.cabs_hi is the P3 function (n2048_p3.py): upper endpoint of the squared modulus, then the square root.
 (3) outcomes are typed.  SetupRefusal (NOT a ValueError) has exactly two subclasses:
        NotCertified       all checks ran; some of C0-C3 is false (the verdicts are in .cert)
        PositivityRefusal  an enclosure that must be > 0 has a lower endpoint <= 0 (.site names the check)
     Anything else that setup raises (AssertionError, ZeroDivisionError, mpmath ComplexResult, ValueError, ...) is an
     ARITHMETIC EXCEPTION: it is not a statement about the key, it is not caught by keygen_certified, and it aborts.
     Classification is by exception type only; no traceback or source text is inspected.
keygen_certified here is the generator "proposal law conditioned on [solver returns] and [setup v1 returns]"."""
import sys, os, types, hashlib, time
SETUP_VERSION = "v1"
SETUP_N = int(os.environ.get("SETUP_N", "1024")); assert SETUP_N in (1024, 2048)
if SETUP_N == 2048: import n2048_p2, n2048
else: os.environ["SIGMA_MODE"] = "falcon"
_argv = sys.argv; sys.argv = sys.argv[:1]
import ref_compare as rc
from ref_compare import N, Q, eb, fft, gram, ffldl_fft, normalize_tree, negmul
sys.argv = _argv
assert N == SETUP_N and eb.SIGMIN == 1.298280334344292

class SetupRefusal(Exception): pass
class NotCertified(SetupRefusal):
    def __init__(self, cert): super().__init__("key not certified: %r" % (cert,)); self.cert = cert
class PositivityRefusal(SetupRefusal):
    def __init__(self, site): super().__init__("enclosure not positive: " + site); self.site = site

def positive(xs, site):
    """refuse unless every interval of xs has lower endpoint > 0 (a NaN endpoint also refuses)"""
    for x in xs:
        if not _LO(x) > 0: raise PositivityRefusal(site)

PATCHES = {"tree_cert.py": [
    ("    assert all(LO(x) > 0 for x in w)\n",
     "    positive(w, 'tree_cert: w_j (root pivots)')\n"),
    ("    res[\"leaf enclosure rel width max log2\"]",
     "    positive(leaves, 'tree_cert: leaf enclosures')\n    res[\"leaf enclosure rel width max log2\"]"),
    ("        s = SIG / iv.sqrt(b);",
     "        positive([b], 'tree_cert: leaf enclosure (exact width)')\n        s = SIG / iv.sqrt(b);"),
  ], "centre_cert.py": [
    ("import tree_cert as tc\nfrom tree_cert import", "import tree_cert_v1 as tc\nfrom tree_cert_v1 import"),
    ("def cabs_hi(x): return IV(HI(iv.sqrt(x.n2())))\n",
     "def cabs_hi(x):\n    h = HI(x.n2()); assert h >= 0\n    return IV(HI(iv.sqrt(IV(h))))\n"),
    ("    assert LO(nd[\"minD11\"]) > 0\n",
     "    positive([nd[\"minD11\"]], 'centre_cert: min D11 of a node')\n"),
    ("    S1 = 2 * sum(IV(HI(x)) for x in nd[\"leaves\"][1]);",
     "    positive(nd[\"leaves\"][0] + nd[\"leaves\"][1], 'centre_cert: leaf enclosures below a node (gain)')\n    S1 = 2 * sum(IV(HI(x)) for x in nd[\"leaves\"][1]);"),
    ("    w = [ff[i].n2() + gf[i].n2() for i in range(N)]\n    g10 =",
     "    w = [ff[i].n2() + gf[i].n2() for i in range(N)]\n    positive(w, 'centre_cert: w_j (root pivots)')\n    g10 ="),
    ("    groot = iv.sqrt(lamroot / minleaf)\n",
     "    positive([minleaf], 'centre_cert: smallest leaf enclosure (root gain)')\n    groot = iv.sqrt(lamroot / minleaf)\n"),
  ]}
SOURCES = {}
def _load(fname, modname):
    d = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(d, fname)).read()
    SOURCES[fname] = hashlib.sha256(src.encode()).hexdigest()
    for a, b in PATCHES[fname]:
        assert src.count(a) == 1, (fname, a); src = src.replace(a, b)
    m = types.ModuleType(modname); m.__file__ = os.path.join(d, fname); m.positive = positive; sys.modules[modname] = m
    av = sys.argv; sys.argv = sys.argv[:1]
    try: exec(compile(src, "%s[setup %s]" % (fname, SETUP_VERSION), "exec"), m.__dict__)
    finally: sys.argv = av
    return m
import mpmath as _mp
_LO = lambda x: _mp.make_mpf(x._mpi_[0])
tcv = _load("tree_cert.py", "tree_cert_v1"); ccv = _load("centre_cert.py", "centre_cert_v1")
assert (tcv.N, tcv.Q, ccv.N, ccv.Q) == (N, Q, N, Q)

def setup(key, seed=-1):
    """extract_e1.setup with the v1 certificate programs and typed outcomes.  The returned state is the one extract_e1.extract uses."""
    f, g, F, G = [list(map(int, p)) for p in key[:4]]
    B = [[g, [-x for x in f]], [G, [-x for x in F]]]
    T = ffldl_fft([[fft(p) for p in row] for row in gram(B)])
    o = {}; r2 = tcv.run(seed, key=key, T=T, out=o); r3 = ccv.certify(seed, key=key, T64=T)
    cert = {"C0": r2["fG-gF=q_exact"], "C1": r2["C1_exact_norm_test"], "C2": r2["C2_tree_test"], "C3": r3["reduced"]["C3"],
            "width_relerr_log2": r2["binary64 width relerr max log2"], "centre_bound_log2": r3["reduced"]["centre error bound log2"]}
    if not all(cert[k] for k in ("C0", "C1", "C2", "C3")): raise NotCertified(cert)
    normalize_tree(T, eb.SIGMA); leaves = []
    def walk(t):
        if len(t) == 3: walk(t[1]); walk(t[2])
        else: leaves.append(t[0])
    walk(T); assert leaves == o["s64"], "normalised leaves differ from the certified widths"
    return {"f": f, "g": g, "F": F, "G": G, "T": T, "cert": cert, "setup": SETUP_VERSION, "reports": (r2, r3)}

def classify(key, seed=-1):
    """(state or None, record); record['class'] is decided by the exception TYPE only."""
    try: st = setup(key, seed); return st, {"class": "certified", "cert": st["cert"]}
    except NotCertified as e: return None, {"class": "refused: C0-C3 verdict", "cert": e.cert}
    except PositivityRefusal as e: return None, {"class": "refused: positivity", "site": e.site}
    except Exception as e: return None, {"class": "arithmetic exception", "exception": type(e).__module__ + "." + type(e).__name__, "message": str(e)[:300]}

def keygen_certified(rng, log=None):
    """proposals from rc.keygen (N = 1024: extract_bench.keygen; N = 2048: n2048.keygen_bounded with the P2 solver) until setup
    v1 returns.  Only SetupRefusal redraws; every other exception propagates."""
    stats = {"raw_proposals": 0, "candidates_reaching_setup": 0, "refusals": [], "keygen_s": 0.0, "setup_s": 0.0}
    while True:
        t = time.perf_counter(); f, g, F, G, tries = rc.keygen(rng); stats["keygen_s"] += time.perf_counter() - t
        stats["raw_proposals"] += tries; stats["candidates_reaching_setup"] += 1; t = time.perf_counter()
        try: st = setup((f, g, F, G))
        except SetupRefusal as e:
            stats["setup_s"] += time.perf_counter() - t; stats["refusals"].append([type(e).__name__, str(e)[:300]])
            if log: log(stats)
            continue
        stats["setup_s"] += time.perf_counter() - t
        return st, [int(x) for x in negmul(st["g"], rc.polyinv(st["f"]))], stats
