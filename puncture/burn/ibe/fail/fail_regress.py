#!/usr/bin/env python3
"""Integer decoder regression on E-1/C-1 keys (IBE_BURN.md 4c(e)).  For each parameter row: sender coins -> u, four v_j
for four distinct slots chosen by a hash of the packed u (shared r, e1) -> bit-packed body -> unpack -> Decompress
(nearest or lower endpoint) -> slot decryption with the extracted s2 -> Decode.  Checks, all in integers:
 (1) packed length equals the table's ciphertext size minus the 32-byte tag; unpack(pack) is the identity;
 (2) Compress(Decompress(Compress(y))) = Compress(y) for every residue y, both rules (boundaries);
 (3) w = Encode(m) + X + e2 + delta_v mod q with X = coefficient of r s1 - (e1 + delta_u) s2 over Z;
 (4) decoded bits equal m.
This is a decoder regression on honest ciphertexts.  It is not the authenticated KEM (no Hc, G, tag, erasure) and it
says nothing about the tail."""
import sys, os, json, hashlib; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "extract"))
import numpy as np, extract_e1 as e1, ref_compare as rc, fail_bound as fb, fail_mills as fm
Q, N, M = fb.Q, fb.N, fb.M; NSLOTS = 131072
ROWS = (("A", "cbd2", 23, 4, 1, "nearest", 3488), ("B", "tern", 22, 4, 1, "nearest", 3360), ("B-low", "tern", 22, 4, 1, "low", 3360),
        ("D-nearest", "cbd2", 22, 4, 1, "nearest", 3360), ("D", "cbd2", 22, 4, 1, "low", 3360), ("E", "cbd2", 23, 3, 1, "nearest", 3360),
        ("F", "tern", 22, 3, 1, "low", 3232), ("C", "cbd4", 21, 3, 4, "nearest", 4256))
def cen(x): x = np.asarray(x) % Q; return np.where(x > Q // 2, x - Q, x)
def draw(rng, name, n):
    if name == "tern": return rng.integers(-1, 2, n)
    eta = {"cbd2": 2, "cbd4": 4}[name]; return rng.integers(0, 2, (eta, n)).sum(0) - rng.integers(0, 2, (eta, n)).sum(0)
def pack(sym, d):
    v = 0
    for i, s in enumerate(sym): v |= int(s) << (i * d)
    return v.to_bytes((len(sym) * d + 7) // 8, "little")
def unpack(b, d, n):
    v = int.from_bytes(b, "little"); return np.array([(v >> (i * d)) & ((1 << d) - 1) for i in range(n)], dtype=np.int64)
def dec_u(sym, d, rule): return fb.decomp(sym, d) % Q if rule == "nearest" else fm.dlow(sym, d)
def slots(ub):
    out = []; ctr = 0
    while len(out) < 4:
        i = int.from_bytes(hashlib.shake_256(ub + bytes([ctr])).digest(4), "little") % NSLOTS; ctr += 1
        if i not in out: out.append(i)
    return out
res = {"falcon.py": "5145a81", "boundaries": {}, "keys": {}}
ya = np.arange(Q, dtype=np.int64)                 # over all residues y (at du = 23 only q of the 2^23 symbols occur)
for d in (23, 22, 21):
    j = fb.comp(ya, d)
    for rule in ("nearest", "low"): res["boundaries"]["Compress(Decompress(Compress(y))) = Compress(y) for all y, du=%d, %s" % (d, rule)] = bool((fb.comp(dec_u(j, d, rule), d) == j).all())
for d in (4, 3):
    j = fb.comp(ya, d); res["boundaries"]["Compress(Decompress(Compress(y))) = Compress(y) for all y, dv=%d" % d] = bool((fb.comp(fb.decomp(j, d) % Q, d) == j).all())
tot = {"bodies": 0, "slot decodes": 0, "bits": 0, "algebra mismatches": 0, "bit errors": 0, "pack mismatches": 0}
for seed in (101, 102):
    key = rc.getkey(seed); h = key[4]; st = e1.setup(key[:4]); rng = np.random.default_rng(1000 + seed); cache = {}; kr = {}
    def uk(i):
        if i not in cache: cache[i] = (rc.hid(i),) + tuple(e1.extract(st, rc.hid(i)))
        return cache[i]
    for tag, name, du, dv, rep, rule, size in ROWS:
        L = 256 * rep; r_ = {"bodies": 0, "slot decodes": 0, "bits": 0, "algebra mismatches": 0, "bit errors": 0, "pack mismatches": 0, "largest |X|": 0}
        for _ in range(7):
            r, ee = draw(rng, name, N), draw(rng, name, N); m = rng.integers(0, 2, 256); enc = np.tile(m, rep)
            y = (rc.negmul(r, h) + ee) % Q; us = fb.comp(y, du); ub = pack(us, du); S = slots(ub); vs = []; e2s = []; v0s = []
            for i in S:
                c = uk(i)[0]; e2 = draw(rng, name, L); v0 = (rc.negmul(r, c)[:L] + e2 + enc * M) % Q; vs.append(fb.comp(v0, dv)); e2s.append(e2); v0s.append(v0)
            body = ub + b"".join(pack(v, dv) for v in vs); r_["pack mismatches"] += int(len(body) + 32 != size)
            # receiver
            us2 = unpack(body[:len(ub)], du, N); vl = (L * dv + 7) // 8; r_["pack mismatches"] += int(not (us2 == us).all())
            u = dec_u(us2, du, rule); du_ = cen(u - y)
            for k, i in enumerate(S):
                c, s1, s2 = uk(i); vsym = unpack(body[len(ub) + k * vl: len(ub) + (k + 1) * vl], dv, L); r_["pack mismatches"] += int(not (vsym == vs[k]).all())
                v = fb.decomp(vsym, dv) % Q; w = (v - np.array(e1.rmul([int(x) for x in u], s2)[:L], dtype=object)) % Q; w = np.array([int(x) for x in w], dtype=np.int64)
                X = np.array(e1.rmul([int(x) for x in r], s1), dtype=object) - np.array(e1.rmul([int(x) for x in ee + du_], s2), dtype=object)
                X = np.array([int(x) for x in X[:L]], dtype=np.int64); dv_ = cen(v - v0s[k])
                r_["algebra mismatches"] += int(((w - (enc * M + X + e2s[k] + dv_)) % Q != 0).sum())
                if rep == 1: dec = ((w + Q // 4) % Q) // M
                else: dec = (np.minimum(w, Q - w).reshape(rep, 256).sum(0) >= Q - 1).astype(int)
                r_["bit errors"] += int((dec != m).sum()); r_["slot decodes"] += 1; r_["bits"] += 256; r_["largest |X|"] = max(r_["largest |X|"], int(np.abs(X).max()))
            r_["bodies"] += 1
        kr[tag] = r_
        for k in tot: tot[k] += r_[k]
        print(seed, tag, r_, flush=True)
    res["keys"][str(seed)] = {"setup returned (C0-C3)": True, "identities extracted": len(cache), "rows": kr}
res["total"] = tot; print(json.dumps(res["boundaries"], indent=1)); print(tot); json.dump(res, open("fail_regress.json", "w"), indent=1)
