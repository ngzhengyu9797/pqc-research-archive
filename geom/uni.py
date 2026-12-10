from la import *
for deg in range(1,7):
    out=[]
    for b in range(3,15):
        pts=[(16,0),(0,0),(1,0),(b-1,1),(b,1),(b+1,1)]
        A=[[pow(x,k,p) for k in range(deg+1)] for x,_ in pts]
        s=solve(A,[v for _,v in pts])
        if s: out.append((b,s[0],len(s[1])))
    print("deg<=",deg,":",len(out),"placements",out[:12])
