# NTRU key recovery written as plain LWE (secret f, error g, m = n samples): proxy for N = 2048, where the estimator's
# NTRU model fails ("Incorrect bounds").  N = 1024 is included to compare the proxy with the NTRU model (975 / 954).
import sys; sys.path.insert(0, "/le")
from estimator import *
from estimator import reduction as _RC
for n, q in ((1024, 8380417), (2048, 16760833), (2048, 8380417)):
    sg = float(1.17 * sqrt(q / (2 * n))); p = LWE.Parameters(n=n, q=q, Xs=ND.DiscreteGaussian(sg), Xe=ND.DiscreteGaussian(sg), m=n)
    for name, mod in (("MATZOV", _RC.MATZOV), ("ADPS16-classical", _RC.ADPS16), ("ADPS16-quantum", _RC.ADPS16("quantum"))):
        try:
            u = LWE.primal_usvp(p, red_cost_model=mod); us = "usvp log2rop %.2f beta %s d %s" % (float(log(u["rop"], 2)), u.get("beta"), u.get("d"))
        except Exception as e: us = "usvp failed: %s" % e
        try:
            b = LWE.primal_bdd(p, red_cost_model=mod); bs = "bdd log2rop %.2f beta %s eta %s" % (float(log(b["rop"], 2)), b.get("beta"), b.get("eta"))
        except Exception as e: bs = "bdd failed: %s" % e
        print("n=%d q=%d sigma=%.2f %s | %s | %s" % (n, q, sg, name, us, bs), flush=True)
