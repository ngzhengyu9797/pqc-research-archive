# Explicit decoders over F_17 and exhaustive check of all 36 message-and-noise combinations for each design.
import pickle, itertools
from la import solve
p=17
NOISE=[(dx,dy) for dx in (-1,0,1) for dy in (-1,0,1)]
class Ctr:                      # counts multiplications between two input-dependent values
    def __init__(s): s.n=0
    def mul(s,a,b): s.n+=1; return a*b%p
# ---- Design 1: independent, one bit per axis. Bit 0 -> coordinate 4, bit 1 -> coordinate 12.
pts=[(3,0),(4,0),(5,0),(11,1),(12,1),(13,1)]
sol=solve([[pow(x,k,p) for k in range(6)] for x,_ in pts],[v for _,v in pts])
P=sol[0]; assert sol[1]==[] and P[5]!=0
al=P[4]*pow(P[5],p-2,p)%p       # x*Q with Q = P5*(x^4 + al x^3) + P3 x^2 + P2 x + P1
def axis_bit(x,c):
    u=c.mul(x,x); v=c.mul(u,(u+al*x)%p); w=c.mul(x,(P[5]*v+P[3]*u+P[2]*x+P[1])%p)
    return (w+P[0])%p
print("Design 1 points: (4,4) (4,12) (12,4) (12,12) for messages 00 01 10 11")
print(f"  per axis: u=x*x; v=u*(u+{al}x); w=x*({P[5]}v+{P[3]}u+{P[2]}x+{P[1]}); bit=w+{P[0]}   (mod 17)")
ok=0
for b1,b2 in itertools.product((0,1),repeat=2):
    for dx,dy in NOISE:
        c=Ctr(); x=((4,12)[b1]+dx)%p; y=((4,12)[b2]+dy)%p
        assert (axis_bit(x,c),axis_bit(y,c))==(b1,b2); ok+=1; n1=c.n
print(f"  verified {ok}/36, multiplications = {n1}")
# ---- Design 2: joint, all four points on the x axis: messages 00 01 10 11 -> x = 1, 4, 7, 10 (y fixed at 0, ignored).
found=pickle.load(open('one_axis5.pkl','rb'))
cen=(1,4,7,10)
def build(sol):
    _,lab,c1,c2,d1,d2=sol
    def circ(x,c):
        x2=c.mul(x,x); x4=c.mul(x2,x2); x8=c.mul(x4,x4); B=[x,x2,x4,x8]
        m4=c.mul(sum(a*b for a,b in zip(c1,B))%p,sum(a*b for a,b in zip(c2,B))%p); B=B+[m4]
        m5=c.mul(sum(a*b for a,b in zip(d1,B))%p,sum(a*b for a,b in zip(d2,B))%p)
        return [1,x,x2,x4,x8,m4,m5]
    xs=[(cc+e)%p for cc in cen for e in (-1,0,1)]
    rows=[circ(x,Ctr()) for x in xs]
    o1=solve(rows,[lab[0][i//3] for i in range(12)]); o2=solve(rows,[lab[1][i//3] for i in range(12)])
    return circ,o1[0],o2[0]
best=min(found,key=lambda s:sum(1 for v in s[2]+s[3]+s[4]+s[5] if v)+sum(1 for o in build(s)[1:] for v in o if v))
circ,o1,o2=build(best)
_,lab,c1,c2,d1,d2=best
print("Design 2 points: (1,0) (4,0) (7,0) (10,0) for messages 00 01 10 11; y is ignored")
print("  a=x*x; b=a*a; c=b*b")
print(f"  m4=({c1[0]}x+{c1[1]}a+{c1[2]}b+{c1[3]}c)*({c2[0]}x+{c2[1]}a+{c2[2]}b+{c2[3]}c)")
print(f"  m5=({d1[0]}x+{d1[1]}a+{d1[2]}b+{d1[3]}c+{d1[4]}m4)*({d2[0]}x+{d2[1]}a+{d2[2]}b+{d2[3]}c+{d2[4]}m4)")
names=["1","x","a","b","c","m4","m5"]
for nm,o in (("bit1",o1),("bit2",o2)): print(f"  {nm} = "+" + ".join(f"{v}*{n}" for v,n in zip(o,names) if v)+"   (mod 17)")
ok=0
for msg,(b1,b2) in enumerate(itertools.product((0,1),repeat=2)):
    for dx,dy in NOISE:
        c=Ctr(); x=(cen[msg]+dx)%p; y=(0+dy)%p
        v=circ(x,c)
        assert (sum(a*b for a,b in zip(o1,v))%p, sum(a*b for a,b in zip(o2,v))%p)==(b1,b2); ok+=1; n2=c.n
print(f"  verified {ok}/36, multiplications = {n2}")
