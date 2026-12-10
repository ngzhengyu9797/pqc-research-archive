import numpy as np, math, itertools
from math import comb, log2
q=3329; n=256
def cbd(eta):
    d={}
    for a in range(eta+1):
        for b in range(eta+1):
            d[a-b]=d.get(a-b,0)+comb(eta,a)*comb(eta,b)/4**eta
    return d
def comp_err(d):
    D={}
    for x in range(q):
        y=round((2**d)*x/q)%(2**d); x2=round(q*y/(2**d))
        e=(x2-x)%q
        if e>q//2: e-=q
        D[e]=D.get(e,0)+1/q
    return D
def add(A,B):
    D={}
    for a,pa in A.items():
        for b,pb in B.items(): D[a+b]=D.get(a+b,0)+pa*pb
    return D
def mul(A,B):
    D={}
    for a,pa in A.items():
        for b,pb in B.items(): D[a*b]=D.get(a*b,0)+pa*pb
    return D
def toarr(D,R):
    a=np.zeros(2*R+1)
    for k,p in D.items(): a[k+R]+=p
    return a
def convpow(a,m):
    # FFT-free exact-ish: repeated squaring with np.convolve (float64, fine to ~1e-300 relative? use log-domain caution)
    res=None; base=a
    while m:
        if m&1: res=base if res is None else np.convolve(res,base)
        m>>=1
        if m: base=np.convolve(base,base)
    return res
def tail(arr,thr):
    c=(len(arr)-1)//2
    return arr[:c-thr+1].sum()+arr[c+thr:].sum()   # |w|>=thr
def delta(k,eta1,eta2,du,dv):
    s=cbd(eta1); r=cbd(eta1); e1=cbd(eta2)
    p1=mul(s,r)                       # e*r
    p2=mul(s,add(e1,comp_err(du)))    # s*(e1+du_err)
    R1=max(abs(x) for x in p1); R2=max(abs(x) for x in p2)
    A=convpow(toarr(p1,R1),n*k); B=convpow(toarr(p2,R2),n*k)
    last=add(cbd(eta2),comp_err(dv)); R3=max(abs(x) for x in last)
    W=np.convolve(np.convolve(A,B),toarr(last,R3))
    p=tail(W,q//4+1)
    return min(1,n*p)
if __name__=="__main__":
    print("check ML-KEM-768 (expect ~2^-164):",log2(delta(3,2,2,10,4)))
    for k,eta1,eta2 in [(3,2,2),(3,3,2),(3,3,3),(3,4,2),(2,3,2)]:
        for du in (10,9,8):
            for dv in (4,3,2,1):
                d=delta(k,eta1,eta2,du,dv)
                ct=k*n*du//8+4*n*dv//8+32
                print(f"k={k} eta1={eta1} eta2={eta2} du={du} dv={dv}  log2(delta_slot)={log2(d) if d>0 else -999:8.1f}  4-slot ct={ct} B  1-slot ct={k*n*du//8+n*dv//8+32}")
