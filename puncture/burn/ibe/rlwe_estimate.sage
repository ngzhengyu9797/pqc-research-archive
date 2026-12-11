# Five-sample ring-LWE rows of IBE_BURN.md section 4, as plain LWE in malb/lattice-estimator (pinned 67e4e7d).
# n = 1024, q = 8380417, secret and error from chi, m = 5 * 1024 scalar samples (the adversary may use fewer).
# The estimator ignores ring structure. Cost models: the estimator's defaults (MATZOV for reduction) for rop,
# plus core-SVP figures 0.292 beta and 0.265 beta from the uSVP and BDD block sizes.
import sys; sys.path.insert(0, "/le")
from estimator import *
n, q = 1024, 8380417
rows = [("uniform {-1,0,1}", ND.Uniform(-1, 1)), ("centred binomial, variance 1 (eta = 2)", ND.CenteredBinomial(2)),
        ("centred binomial, variance 2 (eta = 4)", ND.CenteredBinomial(4))]
for name, X in rows:
    for m in (1024, 5120):
        p = LWE.Parameters(n=n, q=q, Xs=X, Xe=X, m=m, tag=name)
        print("=====", name, "| m =", m, "| stddev", float(X.stddev), flush=True)
        r = LWE.estimate(p, jobs=8)
        for k, v in r.items():
            b = v.get("beta", None)
            print("  summary", k, "log2 rop %.1f" % float(log(v["rop"], 2)), ("beta %d core-SVP classical %.1f quantum %.1f" % (b, 0.292 * b, 0.265 * b)) if b else "", flush=True)
