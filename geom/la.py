p=17
def solve(A,b):
    """Solve A x = b mod p. Returns (particular, nullspace basis) or None."""
    n=len(A); m=len(A[0]); M=[list(r)+[bb] for r,bb in zip(A,b)]
    piv=[]; r=0
    for c in range(m):
        k=next((i for i in range(r,n) if M[i][c]%p),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r]; inv=pow(M[r][c],p-2,p); M[r]=[v*inv%p for v in M[r]]
        for i in range(n):
            if i!=r and M[i][c]%p:
                f=M[i][c]; M[i]=[(v-f*w)%p for v,w in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==n: break
    if any(M[i][m]%p for i in range(r,n)): return None
    x=[0]*m
    for i,c in enumerate(piv): x[c]=M[i][m]
    null=[]
    for c in range(m):
        if c in piv: continue
        v=[0]*m; v[c]=1
        for i,pc in enumerate(piv): v[pc]=(-M[i][c])%p
        null.append(v)
    return x,null
