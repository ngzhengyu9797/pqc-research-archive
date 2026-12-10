import pickle, numpy as np, itertools
from la import solve
from one_axis import rank, quotient, p
hits=pickle.load(open('one_axis_w3.pkl','rb'))
good=[]
for cen,g,c1,c2 in hits:
    pts=[(c+e)%p for c in cen for e in (-1,0,1)]
    one=[1]*12; x=pts; x2=[v*v%p for v in pts]
    m2=[(pow(v,4,p)+g*pow(v,3,p))%p for v in pts] if g is not None else [pow(v,3,p) for v in pts]
    B=[x,x2,m2]
    C1=[sum(a*b[i] for a,b in zip(c1,B))%p for i in range(12)]
    C2=[sum(a*b[i] for a,b in zip(c2,B))%p for i in range(12)]
    m3=[a*b%p for a,b in zip(C1,C2)]
    W2=[one,x,x2,m2]
    if rank(W2+[m3])==4: continue           # trivial product
    good.append((cen,g,c1,c2))
print("non-trivial W3 with a cluster-constant, non-constant function:",len(good))
print(good[:10])
pickle.dump(good,open('one_axis_good.pkl','wb'))
