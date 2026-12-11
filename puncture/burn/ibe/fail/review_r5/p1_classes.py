import numpy as np, collections
from p1_bounds import *
for name, chiname, rep, du, dv, mode in ROWS:
    chi = chi_pmf(chiname); sup = sorted(chi)
    dl = delta_table(du, mode).astype(np.int64)
    a = np.arange(Q, dtype=np.int64)
    cols = [e + dl[(a + e) % Q] for e in sup]
    B = max(int(np.abs(c).max()) for c in cols)
    key = np.zeros(Q, dtype=np.int64)
    for c in cols: key = key * (2*B+1) + (c + B)
    u, idx, cnt = np.unique(key, return_index=True, return_counts=True)
    print(name, chiname, du, mode, "bin sizes:", dict(collections.Counter(np.bincount(comp(a, du)).tolist())) if du < 23 else "lossless")
    laws = collections.defaultdict(float)
    for i, c in zip(idx, cnt):
        eps = [int(col[i]) for col in cols]
        d = collections.defaultdict(float)
        for e, x in zip(sup, eps): d[x*x] += chi[e]
        law = tuple(sorted((k, round(v, 6)) for k, v in d.items()))
        laws[law] += c / Q
        print("   a=%d eps(e)=%s freq=%.6f" % (i, eps, c / Q))
    for law, f in laws.items(): print("   eps^2 law", law, "mean %.4f freq %.6f" % (sum(k*v for k, v in law), f))
