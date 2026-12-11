#!/usr/bin/env python3
"""Deterministic tests of revision C against the enumerated law, on both sides of the 63/64 shift boundary.
The samplers are driven with crafted byte streams, so no event of probability 2^-64 has to be waited for.
For a proposal (z0, b) at inputs (mu, sigma) the enumerated law says: accepted for exactly zc of the 2^64
comparison strings U (those with U < zc), where zc = (approxexp - 1) >> raw_shift if raw_shift <= 63, and for
revision C zc = 0 if raw_shift >= 64 (pinned: zc = (approxexp - 1) >> 63).
usage: FALCON_PY=... python3 test_samplerz_c.py"""
import os, sys, json, random
from math import floor
sys.path.insert(0, os.environ.get("FALCON_PY", "falcon.py"))
import samplerz as P
import samplerz_c as C
SIGMIN = 1.298280334344292

class Stream:
    """plain byte stream (used for the random-stream agreement test)"""
    def __init__(self, data): self.d = bytes(data); self.i = 0
    def __call__(self, k):
        assert self.i + k <= len(self.d), "stream exhausted"
        o = self.d[self.i:self.i + k]; self.i += k; return o

class Script:
    """Scripted source: a list of proposals (z0, b, U). A 9-byte request starts the next proposal; the comparison
    bytes of U are served most significant first, as many as the lazy comparison asks for. Counts bytes served."""
    def __init__(self, props): self.props = list(props); self.j = -1; self.i = 0; self.used = 0
    def __call__(self, k):
        self.used += k
        if k == 9:
            self.j += 1; self.i = 0; return base_bytes(self.props[self.j][0])
        assert k == 1
        z0, b, U = self.props[self.j]; self.i += 1
        if self.i == 1: return bytes([b])
        assert self.i <= 9
        return U.to_bytes(8, "big")[self.i - 2:self.i - 1]

def base_bytes(z0):
    """9 little-endian bytes making basesampler return z0"""
    lo = P.RCDT[z0] if z0 < len(P.RCDT) else 0
    hi = P.RCDT[z0 - 1] if z0 > 0 else 1 << 72
    assert lo < hi
    u = lo; assert sum(int(u < e) for e in P.RCDT) == z0
    return u.to_bytes(9, "little")

def enumerate_prop(mu, sigma, z0, b):
    s = int(floor(mu)); r = mu - s; dss = 1 / (2 * sigma * sigma); ccs = SIGMIN / sigma
    z = b + (2 * b - 1) * z0
    x = ((z - r) ** 2) * dss; x -= (z0 ** 2) * P.INV_2SIGMA2
    raw = int(x * P.ILN2); rr = x - raw * P.LN2
    zc_p = (P.approxexp(rr, ccs) - 1) >> min(raw, 63)
    return raw, zc_p, (zc_p if raw < 64 else 0), z + s

GOOD = (0, 0, 0)   # proposal z0 = 0, b = 0, U = 0: accepted by both for every input used here (zc > 0)
def run(sampler, mu, sigma, first):
    st = Script([first, GOOD])
    out = sampler(mu, sigma, SIGMIN, randombytes=st)
    return out, st.used, st.j

def main():
    rng = random.Random(7); res = {"revision": C.REVISION, "cases": 0, "raw63": 0, "raw64plus": 0, "raw_le_62": 0, "failures": []}
    inputs = [(m, sg) for sg in (SIGMIN, SIGMIN * (1 + 2**-40), 1.3, 1.308, 1.315, 1.33, 1.35, 1.36, 1.37, 1.38, 1.4, 1.5, 1.7772)
              for m in (0.0, 2**-30, 0.1, 0.25, 0.5, 0.75, 0.9, 1 - 2**-30, -6635.961926308475, 44608.3)]
    inputs += [(rng.uniform(-50000, 50000), rng.uniform(SIGMIN, 1.42)) for _ in range(4000)]
    seen = {}
    for mu, sg in inputs:
        for z0 in range(19):
            for b in (0, 1):
                raw, zc_p, zc_c, zout = enumerate_prop(mu, sg, z0, b)
                key = "raw63" if raw == 63 else "raw64plus" if raw >= 64 else "raw_le_62"
                if key == "raw_le_62" and rng.random() > 0.01: continue        # sample the bulk, test every boundary case
                res[key] += 1; res["cases"] += 1; seen[raw] = seen.get(raw, 0) + 1
                gz = enumerate_prop(mu, sg, *GOOD[:2])[3]
                Us = {0, 1, (1 << 64) - 1} | {u for u in (zc_p - 1, zc_p, zc_p + 1) if 0 <= u < 1 << 64}
                for U in Us:
                    for name, smp, zc in (("pinned", P.samplerz, zc_p), ("C", C.samplerz, zc_c)):
                        out, used, j = run(smp, mu, sg, (z0, b, U))
                        want = zout if U < zc else gz              # rejected => sampling continues with the next proposal
                        ok = out == want
                        ok = ok and j == (0 if U < zc else 1)       # rejected <=> exactly one further proposal was read
                        if not ok: res["failures"].append([name, mu, sg, z0, b, raw, U, out, want])
                    # same number of bytes consumed by C on a masked proposal as by the pinned code on that rejection path
                    if raw >= 64 and U >= max(zc_p, 1):
                        a = run(P.samplerz, mu, sg, (z0, b, U))[1]; c = run(C.samplerz, mu, sg, (z0, b, U))[1]
                        if a != c: res["failures"].append(["bytes", mu, sg, z0, b, raw, U, a, c])
                # the one behavioural difference: saturated proposal with U = 0
                if raw >= 64 and zc_p >= 1:
                    res["pinned_accepts_saturated_with_U0"] = res.get("pinned_accepts_saturated_with_U0", 0) + int(run(P.samplerz, mu, sg, (z0, b, 0))[0] == zout)
                    res["C_rejects_saturated_with_U0"] = res.get("C_rejects_saturated_with_U0", 0) + int(run(C.samplerz, mu, sg, (z0, b, 0))[0] == gz and zout != gz)
                    res["saturated_with_zc_pinned_ge_1"] = res.get("saturated_with_zc_pinned_ge_1", 0) + 1
    res["raw_shift_values_seen_near_boundary"] = {str(k): seen[k] for k in sorted(seen) if k >= 60}
    res["max_raw_shift_seen"] = max(seen)
    # identical streams: C and pinned agree on ordinary random streams (difference has probability < 2^-110 per call)
    agree = 0
    for i in range(20000):
        seed = os.urandom(600); mu, sg = inputs[i % len(inputs)]
        agree += P.samplerz(mu, sg, SIGMIN, randombytes=Stream(seed)) == C.samplerz(mu, sg, SIGMIN, randombytes=Stream(seed))
    res["random_stream_agreement"] = [agree, 20000]
    res["failures_count"] = len(res["failures"]); res["failures"] = res["failures"][:10]
    print(json.dumps(res, indent=1))
    assert not res["failures_count"]
main()
