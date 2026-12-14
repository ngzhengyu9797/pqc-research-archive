#!/usr/bin/env python3
"""P3: 4,096-call replay of ONE E-1/C-1 extraction on an N = 2048 key at PREC bits (evidence about that execution only).
The binary64 (mu', sigma') handed to samplerz_c at each of the 2N = 4,096 calls is recorded; the exact recursion is
replayed at PREC bits on the same integers (ref_compare.Ref, exact integer basis, pinned target, integers z + m by the
translation lemma, so the reference centre of call k for the E-1 run is  centre_ref_k - m_k).  Checked per call:
  box of the 3.7 certificate:  SIGMIN <= sigma' <= STOP = 1.7773,  |mu' - mu| <= 2^-23,  |sigma'/sigma - 1| <= 2^-24;
and for the path: (1) sum d_i (y_i - mu_i)^2 = |s|^2, (2) sum ln d_i = 2N ln q, (3) unit-triangularity for a few calls
(exact_ratio.py's identities of 3.11), with d_i = (sigma / tau_i)^2.
usage: FALCON_PY=... Q2048=q KEYDIR2048=dir python3 p3_replay.py name [identity] [prec]"""
import sys, os, json, pickle
a = sys.argv[:]; sys.argv = sys.argv[:1]
import n2048_p3 as p3, n2048
import mpmath as mp
import extract_e1 as e1, ref_compare as rc, exact_ratio as er, samplerz_c, tree_cert as tc
from n2048 import eb
N, Q = eb.N, eb.Q; M = mp.mpf; ident = int(a[2]) if len(a) > 2 else 0; prec = int(a[3]) if len(a) > 3 else 300
key = pickle.load(open(os.path.join(os.environ["KEYDIR"], a[1] + ".pickle"), "rb")); f, g, F, G = [[int(x) for x in p] for p in key[:4]]
st, rec0 = p3.classify(key); assert st is not None, rec0
calls = []; orig = samplerz_c.samplerz
def wrap(mu, sigma, sigmin, rb): z = orig(mu, sigma, sigmin, rb); calls.append((mu, sigma, z)); return z
samplerz_c.samplerz = wrap
c = eb.hid(ident); s1, s2, z, u0, u1 = e1.extract(st, c, want_z=True); samplerz_c.samplerz = orig
assert len(calls) == 2 * N == 4096
ref = rc.Ref(key, prec); mp.mp.prec = prec; sig = M(eb.SIGMA)
v0 = [-x for x in rc.exmul(c, F)]; v1 = rc.exmul(c, f)
m = [[(v0[j] - u0[j]) // Q for j in range(N)], [(v1[j] - u1[j]) // Q for j in range(N)]]
assert all((v0[j] - u0[j]) % Q == 0 and (v1[j] - u1[j]) % Q == 0 for j in range(N))
ml = [m[k][j] for (k, j) in rc.ORDER]; zl = [z[k][j] for (k, j) in rc.ORDER]; assert zl == [int(x[2]) for x in calls]
yl = [x + y for x, y in zip(zl, ml)]; log, _, _ = ref.run(c, yl)
ce = [abs(M(calls[k][0]) + ml[k] - log[k][0]) for k in range(2 * N)]; we = [abs(M(calls[k][1]) / log[k][2] - 1) for k in range(2 * N)]
sp = [x[1] for x in calls]; d = [(sig / t) ** 2 for (_, _, t) in log]
e = sum(d[k] * (yl[k] - log[k][0]) ** 2 for k in range(2 * N)); ns = sum(x * x for x in s1) + sum(x * x for x in s2)
tri = True
for j in (0, 1, 7, 1000, 2047, 4095):
    y2 = list(yl); y2[j] += 5; log2, _, _ = ref.run(c, y2)
    tri &= all(abs(log2[k][0] - log[k][0]) < M(2) ** -(prec - 80) for k in range(j + 1))
lg = lambda x: float(mp.log(x + M(2) ** -(prec + 50), 2))
STOP = tc.STOP; inbox = min(sp) >= eb.SIGMIN and max(sp) <= STOP and max(ce) <= M(2) ** -23 and max(we) <= M(2) ** -24
res = {"key": a[1], "q": Q, "identity": ident, "prec": prec, "calls": len(calls), "setup": rec0,
       "sigma' min, max (binary64)": [min(sp), max(sp)], "SIGMIN, STOP": [eb.SIGMIN, STOP],
       "max |mu' - mu| log2 (box: -23)": lg(max(ce)), "max |sigma'/sigma - 1| log2 (box: -24)": lg(max(we)),
       "every call inside the certificate box": bool(inbox),
       "translation: every (v - u) / q integral": True,
       "identity 1: |sum d (y - mu)^2 / |s|^2 - 1| log2": lg(abs(e / ns - 1)),
       "identity 2: |sum ln d - 2N ln q| log2": lg(abs(sum(mp.log(x) for x in d) - 2 * N * mp.log(Q))),
       "centres of calls <= j unchanged when integer j changes (j = 0, 1, 7, 1000, 2047, 4095)": bool(tri),
       "path ln(P_exact / P_forward)": float(2 * N * mp.log(er.theta(M(0), sig)) - sum(mp.log(er.theta(mu, t)) for (mu, _, t) in log)),
       "min tau": float(min(t for (_, _, t) in log)), "max imag of reference centre log2": lg(max(im for (_, im, _) in log))}
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "p3_replay_q%d_%s_id%d.json" % (Q, a[1], ident))
json.dump(res, open(p, "w"), indent=1, default=str); print(json.dumps(res, indent=1, default=str))
