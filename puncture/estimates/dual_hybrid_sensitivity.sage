# Sensitivity check: dual hybrid (MATZOV routine of lattice-estimator 67e4e7d) with the sample count m varied.
# The default optimiser calls MATZOV.cost without m, which then uses m = params.n = 768.
# Here the same optimiser loop is run with m injected explicitly.
import sys; sys.path.insert(0,"/le")
from estimator import *
from estimator.lwe_dual import MATZOV
from estimator.reduction import RC
class M2(MATZOV):
    mm = None
    @classmethod
    def cost(cls, beta, params, m=None, **kw):
        return super().cost(beta, params, m=cls.mm, **kw)
p = LWE.Parameters(n=768,q=3329,Xs=ND.CenteredBinomial(2),Xe=ND.CenteredBinomial(2),m=1792)
for m in [512,640,704,768,832,896,1024,1280,1536,1792]:
    M2.mm = m
    r = M2()(p)
    print("m =", m, "::", repr(r), flush=True)
