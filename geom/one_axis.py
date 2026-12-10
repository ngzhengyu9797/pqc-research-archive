# One-axis joint design: four clusters {c-1,c,c+1} on the x axis (y unused). Search 4-multiplication circuits
import pickle
# over F_17 computing both bits.  W0={1,x}; m1=x^2; m2 = x^4+g x^3 or x^3 (all classes mod W1); m3=C1*C2, C in W2;
# m4 = D1*D2, D in W3.  Bits must lie in span(W3, m4) on the 12 constrained points.
import numpy as np, itertools, sys
from la import solve
p=17
def rank(M):
    M=[list(r) for r in M]; r=0
    for c in range(len(M[0])):
        k=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r]; inv=pow(M[r][c],p-2,p); M[r]=[v*inv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]%p:
                f=M[i][c]; M[i]=[(v-f*w)%p for v,w in zip(M[i],M[r])]
        r+=1
        if r==len(M): break
    return r
def quotient(vecs,n):
    """rows spanning the annihilator of span(vecs) in F^n: matrix Q with Q v = 0 iff v in span."""
    s=solve([list(v) for v in vecs],[0]*len(vecs))   # null space of the matrix whose rows are vecs
    return s[1]
def placements():
    for c2 in range(3,12):
        for c3 in range(c2+3,15):
            for c4 in range(c3+3,15):
                if c4+1<=15: yield (0,c2,c3,c4)       # 16 = -1 belongs to cluster 0
labelings=[((0,0,1,1),(0,1,0,1)),((0,1,0,1),(0,1,1,0)),((0,0,1,1),(0,1,1,0))]  # the 3 ways to pair clusters (bit pairs span the same space up to these)
hits=[]
if __name__!="__main__": placements=lambda: iter(())
for cen in placements():
    pts=[(c+e)%p for c in cen for e in (-1,0,1)]
    one=[1]*12; x=pts; x2=[v*v%p for v in pts]
    for lab in [labelings[0]]:
        pass
    # span{1,b1,b2} is the same for the three labelings up to which pairing is which: use the full 3-dim space of
    # cluster-constant functions modulo constants instead: cluster indicator vectors.
    ind=[[1 if i//3==k else 0 for i in range(12)] for k in range(4)]
    for g in list(range(p))+[None]:
        m2=[(pow(v,4,p)+g*pow(v,3,p))%p for v in pts] if g is not None else [pow(v,3,p) for v in pts]
        W2=[one,x,x2,m2]
        if rank(W2)<4: continue
        # need C1*C2 in W2 + (cluster-constant functions), non-trivially.
        Q=quotient(W2+ind[1:],12)                    # annihilator; dim 12-7=5 generically
        Qa=np.array(Q,dtype=np.int64)
        B=np.array([x,x2,m2],dtype=np.int64)         # C mod constants
        T=np.einsum('kn,in,jn->kij',Qa,B,B)%p        # k x 3 x 3
        for c1 in itertools.product(range(p),repeat=3):
            nz=next((v for v in c1 if v),None)
            if nz!=1: continue                       # projective normalisation
            M=np.einsum('kij,i->kj',T,np.array(c1))%p
            if rank(M.tolist())<3:
                s=solve(M.tolist(),[0]*len(M)); 
                for c2v in s[1]:
                    hits.append((cen,g,c1,tuple(c2v)))
    print(cen,len(hits),flush=True)
if __name__=="__main__": pickle.dump(hits,open('one_axis_w3.pkl','wb'))
if __name__=="__main__": print("W3 candidates:",len(hits))
