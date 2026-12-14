#!/usr/bin/env python3
"""P3: constructed inputs f(x) = f'(x^2), g(x) = g'(x^2) (supported on even powers only) for the N = 2048 setup.
f', g' rounded Gaussians of deviation 1.17 sqrt(q / 2048) at degree 1024 from default_rng([seed, 2048]); the first pair
passing the generator's norm test and both invertibility tests is solved with the P2 solver and handed to setup.
NOT a draw of the generator's proposal law; a constructed regression input.  Prints the outcome of setup and, on an
exception, its type and traceback.
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p3_even.py seed"""
import sys, os, json, traceback, pickle
a = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p2, n2048
import numpy as np
import extract_e1 as e1, ref_compare as rc
from n2048 import eb, ntrugen
from math import sqrt
seed = int(a[1]); N, Q = eb.N, eb.Q; rng = np.random.default_rng([seed, 2048]); sig = 1.17 * sqrt(Q / N); tries = 0; log = []
kp = os.path.join(os.environ["KEYDIR"], "even_%d.pickle" % seed)
if os.path.exists(kp): f, g, F, G = pickle.load(open(kp, "rb"))
else:
    while True:
        tries += 1; f = [0] * N; g = [0] * N
        f[0::2] = [int(x) for x in np.rint(rng.normal(0, sig, N // 2))]; g[0::2] = [int(x) for x in np.rint(rng.normal(0, sig, N // 2))]
        if ntrugen.gs_norm(f, g, Q) > (1.17 ** 2) * Q: log.append("norm"); continue
        if not eb.invertible(f): log.append("f not invertible"); continue
        if not eb.invertible(g): log.append("g not invertible"); continue
        try: F, G = ntrugen.ntru_solve(f, g)
        except ValueError: log.append("gcd"); continue
        F = [int(c) for c in F]; G = [int(c) for c in G]; log.append("ok"); break
    pickle.dump((f, g, F, G), open(kp, "wb"))
assert not any(f[1::2]) and not any(g[1::2])
z = [x - y for x, y in zip(n2048.karamul(f, G), n2048.karamul(g, F))]; assert z == [Q] + [0] * (N - 1)
res = {"seed": seed, "q": Q, "proposals": log, "fG-gF=q (exact)": True, "F, G odd coefficients all zero": not any(F[1::2]) and not any(G[1::2])}
try: st = e1.setup((f, g, F, G), seed); res["setup"] = {"returned": True, "cert": st["cert"]}
except Exception as e:
    tb = traceback.extract_tb(e.__traceback__)
    res["setup"] = {"returned": False, "exception": type(e).__module__ + "." + type(e).__name__, "message": str(e)[:300],
                    "frames": ["%s:%d %s: %s" % (os.path.basename(x.filename), x.lineno, x.name, (x.line or "")[:110]) for x in tb[-4:]]}
print(json.dumps(res, indent=1, default=str))
