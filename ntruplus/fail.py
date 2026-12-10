# NTRU+ decryption-failure estimate: honest r = CBD1(H(m)) versus sender-chosen r.
# c*f = 3(g'r + f'm) + m in Z_q[x]/(x^n - x^(n/2) + 1), q = 3457; failure if a coefficient leaves (-q/2, q/2).
# Coefficient 0 of a product a*b is a sum of n/2 independent terms  a(b + b') + a'b'  (decomposition as in NTTRU).
# Convolution in double precision (all terms positive, values far above the underflow limit); union bound over n.
import itertools, sys, math
import numpy as np
q=3457
psi={-1:0.25,0:0.5,1:0.25}
def term(bdist):                    # distribution of a(b+b') + a'b' on support -3..3
    T=np.zeros(7)
    for a,a2 in itertools.product(psi,repeat=2):
        for (b,b2),pb in bdist.items(): T[a*(b+b2)+a2*b2+3]+=psi[a]*psi[a2]*pb
    return T
def power(A,k):
    R=np.array([1.0])
    while k:
        if k&1: R=np.convolve(R,A)
        A=np.convolve(A,A); k>>=1
    return R
honest=term({(b,b2):psi[b]*psi[b2] for b in psi for b2 in psi})
worst=term({(1,1):1.0})             # sender sets every coefficient of r to +1
half=term({(1,0):1.0})              # sanity: weight-n/2 r laid out to avoid the doubled terms
def delta(tr,n):
    S=np.convolve(power(tr,n//2),power(honest,n//2)); c=(len(S)-1)//2
    tail=sum(S[i]*pm for i in range(len(S)) for m,pm in psi.items() if abs(3*(i-c)+m)>(q-1)//2)
    return math.log2(n*tail)
for n,spec in ((768,-379),(864,-340),(1152,-260)):
    print(f"n={n}: honest r log2(delta) ~ {delta(honest,n):.1f} (spec Table 7: {spec});  sender-chosen r (all +1) ~ {delta(worst,n):.1f}")
