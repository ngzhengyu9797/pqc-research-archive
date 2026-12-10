#!/usr/bin/env python3
"""Rough parameter scan for the identity-based burn pool (DLP-type IBE over Z_q[x]/(x^N+1)).
Everything here is a heuristic estimate: Gaussian tail for failure, core-SVP (primal uSVP, 0.292*beta) for hardness.
Not a substitute for the lattice estimator or an exact failure computation."""
import math
from math import log, log2, pi, e, sqrt, erfc

def delta(b): return ((b/(2*pi*e))*(pi*b)**(1/b))**(1/(2*(b-1)))

def primal_beta(n, q, sigma, mmax):
    """smallest BKZ block size solving LWE(n, q, secret=error std sigma) with at most mmax samples (uSVP, 2016 estimate)"""
    best = None
    for b in range(60, 3000, 2):
        d0 = delta(b); ok = False
        for m in range(max(b - n, 50), mmax + 1, 8):
            d = n + m + 1
            if d < b: continue
            if sigma*sqrt(b) <= d0**(2*b - d - 1) * q**(m/d):
                ok = True; break
        if ok: return b
    return best

def forge_beta(N, q, bound):
    """smallest beta such that BKZ-beta finds a lattice vector of norm <= bound in the q-ary NTRU lattice (dim <= 2N)"""
    for b in range(60, 3000, 2):
        d0 = delta(b)
        for d in range(N + 50, 2*N + 1, 8):
            if d0**d * q**(N/d) <= bound: return b
    return None

def keyrec_beta(N, q, sf):
    return primal_beta(N, q, sf, N)

def sampler_sigma(N, q, eps_log=-64):
    # Falcon-style: sigma = (1/pi) sqrt(ln(4N(1+1/eps))/2) * 1.17 sqrt(q)
    return (1/pi)*sqrt(log(4*N*(1 + 2.0**(-eps_log)))/2)*1.17*sqrt(q)

def fail(N, q, du, dv, var_r, var_e, mbits=256):
    s = sampler_sigma(N, q)
    cu = (q/2**du)**2/12 if du else 0.0          # rounding of u, treated as uniform
    var = N*s*s*(var_r + var_e + cu) + var_e
    thr = q/4 - (q/2**(dv+1))                    # rounding of v is bounded, subtract it
    if thr <= 0: return 0.0, s
    z = thr/sqrt(var)
    p1 = erfc(z/sqrt(2))
    return (log2(mbits*p1) if p1 > 0 else -9999), s

if __name__ == "__main__":
    # sanity anchors
    print("anchor ML-KEM-768 primal beta:", primal_beta(768, 3329, 1.0, 768), "(published about 625)")
    s512 = sampler_sigma(512, 12289); print("anchor Falcon-512 sampler sigma: %.1f (spec 165.7)" % s512)
    print("anchor Falcon-512 forgery beta:", forge_beta(512, 12289, 1.1*s512*sqrt(1024)), "(spec 411) key-recovery beta:",
          keyrec_beta(512, 12289, 1.17*sqrt(12289/1024)), "(spec 458)")
    print()
    print("  N  log2q  du dv | per-slot fail | LWE beta bits | forge beta bits | keyrec beta bits |  pk B   ct B  user-key B  131072 keys MiB")
    for N in (512, 1024):
        for lq in (21, 22, 23, 24, 25, 27):
            q = 2**lq; var = 2/3                 # r, e1, e2 uniform in {-1,0,1} as in Ducas-Lyubashevsky-Prest
            m = N + 4*256                        # LWE samples the adversary sees: u (N) and 256 coefficients of each v_j
            bl = primal_beta(N, q, sqrt(var), m)
            s = sampler_sigma(N, q)
            bf = forge_beta(N, q, 1.1*s*sqrt(2*N)); bk = keyrec_beta(N, q, 1.17*sqrt(q/(2*N)))
            for du in (0, lq-1, lq-2, lq-3, lq-4):
                for dv in (2, 3, 4):
                    f, _ = fail(N, q, du, dv, var, var)
                    if f > -20 or f < -400: continue
                    bu = du if du else lq
                    ct = math.ceil(N*bu/8) + 4*math.ceil(256*dv/8) + 32
                    ukbits = log2(s) + 2.6       # entropy-coded Gaussian, roughly log2(sigma)+2.05, plus slack
                    uk = math.ceil(N*ukbits/8)
                    print("%4d  %2d    %2d %2d |  2^%7.1f   | %4d  %5.0f  | %4d  %5.0f   | %4d  %5.0f    | %5d %6d  %6d   %8.0f" % (
                        N, lq, bu, dv, f, bl, 0.292*bl, bf, 0.292*bf, bk, 0.292*bk, math.ceil(N*lq/8), ct, uk, uk*131072/2**20))
