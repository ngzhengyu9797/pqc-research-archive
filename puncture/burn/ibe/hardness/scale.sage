# Exploratory only: plain-LWE uSVP/BDD block sizes at larger dimensions, to size a possible redesign (IBE_BURN.md 4d).
# q is scaled as q ~ N (the decoding noise is ~ sqrt(N) * sigma_user * sigma_chi with sigma_user ~ sqrt(q)), rounded to a
# power of two; NO failure bound, NO trapdoor construction and NO compression analysis exists for these rows.
import sys; sys.path.insert(0, "/le")
from estimator import *
from estimator.reduction import RC
from estimator.lwe_primal import primal_usvp, primal_bdd
for n, q in ((1024, 8380417), (1536, 2**23), (1536, 2**24), (2048, 2**24), (2048, 2**25)):
    for name, X in (("ternary", ND.Uniform(-1, 1)), ("cbd-var1", ND.CenteredBinomial(2)), ("cbd-var2", ND.CenteredBinomial(4))):
        p = LWE.Parameters(n=n, q=q, Xs=X, Xe=X, m=n)
        u = primal_usvp(p, red_cost_model=RC.ADPS16); b = primal_bdd(p, red_cost_model=RC.MATZOV)
        print("n %d log2q %.2f %-9s usvp beta %d core-SVP %.1f / %.1f | bdd(MATZOV) beta %d log2rop %.1f" % (n, float(log(q, 2)), name, u["beta"], 0.292 * u["beta"], 0.265 * u["beta"], b["beta"], float(log(b["rop"], 2))), flush=True)
