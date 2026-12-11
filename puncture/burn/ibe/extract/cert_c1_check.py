#!/usr/bin/env python3
"""Soundness test of cert_c1.py (not part of the certificate): the exact output law of samplerz_c.py at points of the
theorem box, at 300 bits, against the certified bound.  Includes mu' = -2^-55 and neighbours (fractional centre
rounds to 1.0), sigma' at SIGMIN and at STOP, and the corners of the perturbation box.
usage: FALCON_PY=... python3 cert_c1_check.py cert_c1_128_128_16.json [n]"""
import sys, json, random
sys.argv, argv = [sys.argv[0], "none"], sys.argv
src = open("certify_c.py").read().split('if __name__ == "__main__":')[0]
exec(src)
import cert_c1 as K
cert = json.load(open(argv[1])); B = cert["lnR_513_per_call_upper_bound"]; n = int(argv[2]) if len(argv) > 2 else 3000
rng = random.Random(23); mx = (-1.0, None); edge = (-1.0, None)
EDGE_MU = [-2.0**-55, -2.0**-54, -2.0**-60, 7 - 2.0**-52, -3 - 2.0**-53 * 4, -2.0**-1074, 1e-300, 0.0]
for i in range(n):
    sp = rng.choice([K.SIGMIN, K.STOP, rng.uniform(K.SIGMIN, 1.31), rng.uniform(K.SIGMIN, K.STOP), float(np.nextafter(K.SIGMIN, 2))])
    is_edge = i % 4 == 0
    mu = rng.choice(EDGE_MU) if is_edge else rng.choice([rng.random(), rng.uniform(-50000, 50000), 0.25, 0.5, 1 - 2**-30, rng.uniform(0.2, 0.3)])
    c = rng.choice([K.DC, -K.DC, rng.uniform(-K.DC, K.DC)]); t = rng.choice([K.DS, -K.DS, rng.uniform(-K.DS, K.DS)])
    v, _ = exact_lnR(mu, sp, c, t)
    if v > mx[0]: mx = (v, {"mu'": mu, "sigma'": sp, "mu' - mu": c, "sigma'/sigma - 1": t})
    if is_edge and v > edge[0]: edge = (v, {"mu'": mu, "sigma'": sp, "mu' - mu": c, "sigma'/sigma - 1": t})
out = {"points": n, "certified_bound": B, "largest_exact_lnR": mx[0], "at": mx[1], "exact/bound": mx[0] / B,
       "largest_exact_lnR_at_rounding_edge_centres": edge[0], "edge_at": edge[1], "all_below_bound": bool(mx[0] <= B)}
print(json.dumps(out, indent=1)); json.dump(out, open("cert_c1_check.json", "w"), indent=1)
