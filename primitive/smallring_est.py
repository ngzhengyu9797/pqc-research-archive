# Estimates (not measurements): core-SVP and decryption failure for smaller-ring Module-LWE variants of ML-KEM-768.
import sys, io, contextlib
sys.path.insert(0, '.')
from math import log
from proba_util import *
from MLWE_security import MLWE_summarize_attacks, MLWEParameterSet
def fail(n, l, eta, q, dk, du, dv, B, ncoef):
    chis = build_centered_binomial_law(eta); chie = chis
    Rk = build_mod_switching_error_law(q, 2**dk); Rc = build_mod_switching_error_law(q, 2**du)
    B1 = law_product(chie, law_convolution(chis, Rk)); B2 = law_product(chis, law_convolution(chie, Rc))
    C = law_convolution(iter_law_convolution(B1, l*n), iter_law_convolution(B2, l*n))
    D = law_convolution(C, law_convolution(build_mod_switching_error_law(q, 2**dv), chie))
    return log(ncoef * tail_probability(D, q / 2**(B+1)) + 2.**-400) / log(2)
def sec(n, l, eta, q):
    f = io.StringIO()
    with contextlib.redirect_stdout(f): MLWE_summarize_attacks(MLWEParameterSet(n, l, l+1, eta, q))
    return ' | '.join(x.strip() for x in f.getvalue().splitlines() if 'rimal' in x or 'ual' in x)
import math
rows = [  # name, n, l, eta, q, dk, du, dv, B(bits/coef), message coefficients
 ("ML-KEM-768",                         256, 3, 2, 3329, 12, 10, 4, 1, 256),
 ("n=128 l=6, 2 bits/coef, q=3329 dv=5",128, 6, 2, 3329, 12, 10, 5, 2, 128),
 ("n=128 l=6, 2 bits/coef, q=3329 dv=6",128, 6, 2, 3329, 12, 10, 6, 2, 128),
 ("n=128 l=6, 2 bits/coef, q=7681",     128, 6, 2, 7681, 13, 11, 6, 2, 128),
 ("n=128 l=7, 2 bits/coef, q=7681",     128, 7, 2, 7681, 13, 11, 6, 2, 128),
 ("n=128 l=6, two v polys, 1 bit/coef", 128, 6, 2, 3329, 12, 10, 4, 1, 256),
 ("n=64 l=12, four v polys, 1 bit/coef", 64,12, 2, 3329, 12, 10, 4, 1, 256),
 ("n=64 l=12, 4 bits/coef, q=3329",      64,12, 2, 3329, 12, 10, 7, 4, 64),
]
for name, n, l, eta, q, dk, du, dv, B, nc in rows:
    nv = nc // n
    pk = 32 + nv * l * n * dk // 8; ct = (l * n * du + nc * dv) // 8
    print(f"{name:38s} fail 2^{fail(n,l,eta,q,dk,du,dv,B,nc):7.1f}  pk {pk} ct {ct}  matrix coeffs {l*l*n}")
    print("    ", sec(n, l, eta, q))
