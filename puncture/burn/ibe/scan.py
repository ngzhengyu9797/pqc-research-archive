import math
from math import sqrt, log2, erfc
from params import primal_beta, forge_beta, keyrec_beta, sampler_sigma
# repetition code: each of 256 message bits is carried by `rep` coefficients of v_j (soft sum). u compressed to du bits.
def fail(N,q,du,dv,var,rep):
    s=sampler_sigma(N,q); cu=(q/2**du)**2/12 if du<math.log2(q) else 0
    v=N*s*s*(2*var+cu)+var+(q/2**dv)**2/12      # rounding of v as uniform noise (summed over rep coefficients)
    z=(q/4)*rep/sqrt(rep*v); p=erfc(z/sqrt(2)); return log2(256*p) if p>0 else -999
print(" N lq var rep du dv | fail | LWE beta bits(c) bits(q) | forge beta | keyrec beta | pk ct userkey MiB(131072)")
for N in (1024,):
  for lq in (17,18,19,20,21,22,23):
    q=2**lq
    for var,name in ((2/3,"tern"),(1.0,"cbd2"),(2.0,"cbd4")):
      for rep in (1,4):
        m=N+4*256*rep
        bl=primal_beta(N,q,sqrt(var),m); s=sampler_sigma(N,q)
        bf=forge_beta(N,q,1.1*s*sqrt(2*N)); bk=keyrec_beta(N,q,1.17*sqrt(q/(2*N)))
        best=None
        for du in range(lq,lq-6,-1):
          for dv in (1,2,3,4):
            f=fail(N,q,du,dv,var,rep)
            if f>-30: continue
            ct=N*du//8+4*(256*rep*dv//8)+32
            if best is None or ct<best[0]: best=(ct,du,dv,f)
        if best is None: continue
        ct,du,dv,f=best; uk=math.ceil(N*(log2(s)+2.6)/8)
        print("%d %d %s %d %d %d | 2^%.1f | %d %.0f %.0f | %d | %d | %d %d %d %.0f"%(N,lq,name,rep,du,dv,f,bl,.292*bl,.265*bl,bf,bk,N*lq//8,ct,uk,uk*131072/2**20))
