# One-axis design, 5 multiplications: fix W2 (g), enumerate m3, m4, m5 by kernel conditions.
import itertools, pickle, sys, random
from la import solve
from one_axis import rank, p
def comb(c,B): return [sum(a*b[i] for a,b in zip(c,B))%p for i in range(len(B[0]))]
def proj(k):
    for c in itertools.product(range(p),repeat=k):
        nz=next((v for v in c if v),None)
        if nz==1: yield c
def annih(vecs): return solve([list(v) for v in vecs],[0]*len(vecs))[1]
def step(W,target,pts):
    """all (C1,C2) with C in W mod constants such that C1*C2 lies in span(W,target) but not in span(W)."""
    n=len(pts); Q=annih(W+target); B=W[1:]            # W[0] is the all-ones vector
    k=len(B); out=[]
    T=[[[sum(q[i]*B[a][i]*B[b][i] for i in range(n))%p for b in range(k)] for a in range(k)] for q in Q]
    for c1 in proj(k):
        M=[[sum(c1[a]*T[q][a][b] for a in range(k))%p for b in range(k)] for q in range(len(Q))]
        if rank(M)<k:
            for c2 in solve(M,[0]*len(M))[1]:
                m=[u*v%p for u,v in zip(comb(c1,B),comb(c2,B))]
                if rank(W+[m])>len(W): out.append((c1,tuple(c2),m))
    return out
if __name__=="__main__":
    random.seed(1)
    labelings=[((0,0,1,1),(0,1,0,1)),((0,0,1,1),(0,1,1,0)),((0,1,0,1),(0,1,1,0))]
    cens=[(c1,c2,c3,c4) for c1 in [1] for c2 in range(4,17) for c3 in range(c2+3,17) for c4 in range(c3+3,17) if c4+1<=16+0 and (c4+1)%p!=c1-1]
    found=[]
    for cen in cens:
        pts=[(c+e)%p for c in cen for e in (-1,0,1)]
        if len(set(pts))<12: continue
        one=[1]*12; x=pts; x2=[v*v%p for v in pts]; x4=[pow(v,4,p) for v in pts]; x8=[pow(v,8,p) for v in pts]
        W3=[one,x,x2,x4,x8]
        if rank(W3)<5: continue
        for lab in labelings:
            b1=[lab[0][i//3] for i in range(12)]; b2=[lab[1][i//3] for i in range(12)]
            s4=step(W3,[b1,b2],pts)
            for c1,c2,m4 in s4:
                W4=W3+[m4]
                s5=step(W4,[b1,b2],pts)
                for d1,d2,m5 in s5:
                    W5=W4+[m5]
                    if rank(W5+[b1])==len(W5) and rank(W5+[b2])==len(W5):
                        found.append((cen,lab,c1,c2,d1,d2)); print("FOUND",cen,lab,c1,c2,d1,d2,flush=True)
                if found: break
            print(cen,lab,len(s4),len(found),flush=True)
            if found: break
        if found: break
    pickle.dump(found,open('one_axis5.pkl','wb'))
