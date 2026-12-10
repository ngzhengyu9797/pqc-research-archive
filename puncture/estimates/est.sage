import sys; sys.path.insert(0,"/le")
from estimator import *
from sage.all import oo
import estimator
for m,name in [(768,"LWE{3,3,1} m=768"),(1024,"Kyber768 ct m=1024"),(1792,"LWE{7,3,1} m=1792")]:
    p = LWE.Parameters(n=768,q=3329,Xs=ND.CenteredBinomial(2),Xe=ND.CenteredBinomial(2),m=m,tag=name)
    print("=====",name, flush=True)
    r = LWE.estimate(p, jobs=8)
