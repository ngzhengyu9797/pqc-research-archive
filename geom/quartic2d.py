# All polynomials of total degree <=4 over F_17 in (x,y) constant on the 3x3 box centred at the origin:
# f = c0 + (x^3-x)(a+b x+g y) + (y^3-y)(d+e x+z y).  Enumerate up to scaling; list other boxes where f is constant.
import numpy as np, itertools
p=17
X,Y=np.meshgrid(np.arange(p),np.arange(p),indexing='ij')
cx=(X**3-X)%p; cy=(Y**3-Y)%p
basis=np.stack([cx,cx*X%p,cx*Y%p,cy,cy*X%p,cy*Y%p]).astype(np.int64)   # 6 x 17 x 17
found={}
total=0
for lead in range(6):           # first nonzero coefficient = 1 at position `lead`
    k=5-lead
    tail=np.array(list(itertools.product(range(p),repeat=k)),dtype=np.int64).reshape(p**k,k)
    C=np.zeros((len(tail),6),dtype=np.int64); C[:,lead]=1; C[:,lead+1:]=tail
    for s in range(0,len(C),20000):
        c=C[s:s+20000]
        F=np.tensordot(c,basis,axes=1)%p            # n x 17 x 17
        ok=np.ones(F.shape,dtype=bool)
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                if dx or dy: ok&=(np.roll(F,(-dx,-dy),axis=(1,2))==F)
        cnt=ok.reshape(len(c),-1).sum(1)
        for i in np.nonzero(cnt>=2)[0]:
            cen=[(int(a),int(b),int(F[i,a,b])) for a,b in zip(*np.nonzero(ok[i]))]
            found[tuple(int(v) for v in c[i])]=cen
        total+=len(c)
print("candidates enumerated:",total,"; with a second constant box:",len(found))
import collections
hist=collections.Counter()
good=[]
for c,cen in found.items():
    vals=set(v for _,_,v in cen)
    hist[(len(cen),len(vals))]+=1
    if len(vals)>=2: good.append((c,cen))
print("histogram (number of constant boxes, distinct values):",sorted(hist.items()))
print("with >=2 distinct values:",len(good))
for c,cen in good[:20]: print(c,cen)
import pickle; pickle.dump(found,open('quartic_found.pkl','wb'))
