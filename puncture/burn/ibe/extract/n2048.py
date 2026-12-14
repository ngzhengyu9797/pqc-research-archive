#!/usr/bin/env python3
"""N = 2048 pilot loader (PILOT_N2048.md).  Exploratory: nothing here is an adopted parameter set.

`import n2048` BEFORE any other module of this directory.  It
  1. adds the 2,048 FFT roots that falcon.py's table lacks (principal square roots of the 1,024 table, binary64);
  2. installs as `extract_bench` a copy of extract_bench.py with N = 2048, Q = $Q2048 (default 16760833) and the
     identity-hash mask set to the bit length of Q; SIGMA_MODE=falcon, so eta = 1.298280334344292 is kept;
  3. replaces falcon.py's ntrugen.reduce by the BOUNDED reduction below and extract_bench.keygen by keygen_bounded,
     which draws the same proposals in the same order from the same rng and logs every refusal reason;
  4. points ref_compare's key cache at $KEYDIR2048 (default ~/ibe_keys_2048/q<Q>), so N = 1024 pickles are never read.
tree_cert.py, centre_cert.py, ref_compare.py, samplerz_c.py and extract_e1.py are then imported unmodified.

Bounded reduction (replaces Algorithm 7 of Falcon as coded in ntrugen.reduce):
  degree 2 and 4: exact.  k = round(A adj(D) / det) coefficientwise in exact integers, A = F f* + G g*, D = f f* + g g*.
     degree 4: D = d0 + d1 (x - x^3), adj(D) = D(-x) = d0 - d1 (x - x^3), det = d0^2 - 2 d1^2.
     degree 2: D = d0, det = d0.          Rounding: floor((2 a + det) / (2 det)), det > 0 (round half up; deterministic).
     One subtraction (F, G) -= k (f, g); no loop.
  degree >= 8: falcon.py's binary64 loop, unchanged arithmetic, stopped by a deterministic limit:
     at most LIMIT(n, Size0 - size) = 4 + (Size0 - size) // 16 passes that change (F, G); Size0 is the 8-bit-rounded
     bit size of the unreduced (F, G), size that of (f, g).  A pass that would exceed the limit raises ReduceLimit.
  ReduceLimit is a ValueError, so the generator discards the candidate and draws a fresh proposal, exactly as it does
  when gcd(Res(f), Res(g)) != 1."""
import sys, os, cmath, types, time
from math import sqrt, gcd
Qn = int(os.environ.get("Q2048", "16760833")); Nn = 2048
sys.path.insert(0, os.environ["FALCON_PY"])
import fft_constants
if 2048 not in fft_constants.roots_dict:
    fft_constants.roots_dict[2048] = [s * cmath.sqrt(w) for w in fft_constants.roots_dict[1024] for s in (1, -1)]
_d = os.path.dirname(os.path.abspath(__file__)); _src = open(os.path.join(_d, "extract_bench.py")).read()
def _sub(s, x, y):
    assert s.count(x) == 1, x; return s.replace(x, y)
_src = _sub(_src, "N, Q = 1024, 8380417", "N, Q = %d, %d" % (Nn, Qn)); _bits = Qn.bit_length(); assert _bits in (23, 24)
_src = _sub(_src, "& 0x7FFFFF", "& 0x%X" % ((1 << _bits) - 1))
os.environ["SIGMA_MODE"] = "falcon"
_argv = sys.argv; sys.argv = sys.argv[:1]
eb = types.ModuleType("extract_bench"); eb.__file__ = os.path.join(_d, "extract_bench.py"); sys.modules["extract_bench"] = eb
exec(compile(_src, "extract_bench.py[N=2048]", "exec"), eb.__dict__)
sys.argv = _argv
assert (eb.N, eb.Q) == (Nn, Qn) and (Qn - 1) % (2 * Nn) == 0 and eb.SIGMIN == 1.298280334344292
import numpy as np, ntrugen
from ntrugen import karamul, bitsize
from fft import fft, ifft, add_fft, mul_fft, adj_fft, div_fft

class ReduceLimit(ValueError): pass
STATS = []                      # one record per reduce call: (degree, Size0 - size, passes, "exact" | "float")
EXACT_DEGREES = (2, 4)
def LIMIT(n, gap): return 4 + gap // 16

def _nmul(a, b):
    n = len(a); c = [0] * n
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if i + j < n: c[i + j] += x * y
                else: c[i + j - n] -= x * y
    return c
def _adj(a): return [a[0]] + [-x for x in a[:0:-1]]
def _rdiv(a, d): return (2 * a + d) // (2 * d)       # nearest integer to a / d, d > 0, halves up
def adjdet(D):
    """(adj, det) with D * adj = det in Z[x]/(x^n + 1), det an integer: D(x) D(-x) = E(x^2), recurse on E in degree n/2."""
    n = len(D)
    if n == 1: return [1], D[0]
    Dm = [(-c if i & 1 else c) for i, c in enumerate(D)]; P = _nmul(D, Dm); assert not any(P[1::2])
    a, det = adjdet(P[0::2]); up = [0] * n; up[0::2] = a
    adj = _nmul(Dm, up); c = gcd(det, *adj); c = -c if det < 0 else c
    return [v // c for v in adj], det // c
def projection(f, g, F, G):
    """(num, det): the exact Babai coefficient vector of (F, G) on (f, g) is num / det, det > 0.  Any power-of-two degree.
    Degree 4: D = d0 + d1 (x - x^3), adj(D) = D(-x), det = d0^2 - 2 d1^2 (asserted)."""
    n = len(f); A = [x + y for x, y in zip(_nmul(F, _adj(f)), _nmul(G, _adj(g)))]; D = [x + y for x, y in zip(_nmul(f, _adj(f)), _nmul(g, _adj(g)))]
    if n == 2: assert D[1] == 0; adj, det = [1, 0], D[0]
    elif n == 4: assert D[2] == 0 and D[3] == -D[1]; adj, det = [D[0], -D[1], 0, D[1]], D[0] ** 2 - 2 * D[1] ** 2
    else: adj, det = adjdet(D)                      # diagnostics only (pilot_deg8.py); the generator uses n = 4
    assert _nmul(D, adj) == [det] + [0] * (n - 1)
    assert det > 0                                  # det = N(D) = prod over embeddings of (|f|^2 + |g|^2) > 0
    return _nmul(A, adj), det
def reduce_exact(f, g, F, G):
    num, det = projection(f, g, F, G); k = [_rdiv(a, det) for a in num]
    fk, gk = _nmul(f, k), _nmul(g, k)
    return [a - b for a, b in zip(F, fk)], [a - b for a, b in zip(G, gk)]

def reduce(f, g, F, G):
    n = len(f); bs = lambda p: max(bitsize(min(p)), bitsize(max(p)))
    size = max(53, bs(f), bs(g)); Size0 = max(53, bs(F), bs(G))
    if n in EXACT_DEGREES:
        F, G = reduce_exact(f, g, F, G); STATS.append((n, Size0 - size, 1, "exact")); return F, G
    lim = LIMIT(n, max(0, Size0 - size)); passes = 0
    fa_fft = fft([e >> (size - 53) for e in f]); ga_fft = fft([e >> (size - 53) for e in g])
    den_fft = add_fft(mul_fft(fa_fft, adj_fft(fa_fft)), mul_fft(ga_fft, adj_fft(ga_fft)))
    while 1:
        Size = max(53, bs(F), bs(G))
        if Size < size: break
        Fa_fft = fft([e >> (Size - 53) for e in F]); Ga_fft = fft([e >> (Size - 53) for e in G])
        num_fft = add_fft(mul_fft(Fa_fft, adj_fft(fa_fft)), mul_fft(Ga_fft, adj_fft(ga_fft)))
        k = [int(round(e)) for e in ifft(div_fft(num_fft, den_fft))]
        if all(e == 0 for e in k): break
        if passes == lim:
            STATS.append((n, Size0 - size, passes, "limit")); raise ReduceLimit("degree %d: more than %d passes (gap %d bits)" % (n, lim, Size0 - size))
        passes += 1
        fk = karamul(f, k); gk = karamul(g, k)
        for i in range(n):
            F[i] -= fk[i] << (Size - size); G[i] -= gk[i] << (Size - size)
    STATS.append((n, Size0 - size, passes, "float")); return F, G
ntrugen.reduce = reduce

def keygen_bounded(rng, log=None):
    """Same proposal law, order and rng consumption as extract_bench.keygen.  Returns (f, g, F, G, tries).
    log (a list) receives one entry per proposal: 'norm', 'f not invertible', 'g not invertible', 'gcd', 'reduce limit: ...', 'ok'."""
    sig_fg = 1.17 * sqrt(eb.Q / (2 * eb.N)); tries = 0; note = (lambda s: log.append(s)) if log is not None else (lambda s: None)
    while True:
        tries += 1
        f = [int(x) for x in np.rint(rng.normal(0, sig_fg, eb.N))]; g = [int(x) for x in np.rint(rng.normal(0, sig_fg, eb.N))]
        if ntrugen.gs_norm(f, g, eb.Q) > (1.17 ** 2) * eb.Q: note("norm"); continue
        if not eb.invertible(f): note("f not invertible"); continue
        if not eb.invertible(g): note("g not invertible"); continue
        try: F, G = ntrugen.ntru_solve(f, g)
        except ReduceLimit as e: note("reduce limit: %s" % e); continue
        except ValueError: note("gcd"); continue
        note("ok"); return f, g, [int(c) for c in F], [int(c) for c in G], tries
eb.keygen = keygen_bounded
os.environ.setdefault("KEYDIR", os.environ.get("KEYDIR2048", os.path.expanduser("~/ibe_keys_2048/q%d" % Qn))); os.makedirs(os.environ["KEYDIR"], exist_ok=True)
