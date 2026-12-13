# Hardness estimates for IBE_BURN.md (2026-12-13).  malb/lattice-estimator pinned at 67e4e7d, mounted at /le.
# usage: sage est.sage <task index> | sage est.sage list
# Every task prints one block; run all tasks with run_est.sh.  Plain (unstructured) LWE / NTRU models throughout.
import sys; sys.path.insert(0, "/le")
from estimator import *
from estimator.lwe_dual import MATZOV as _MZ
from estimator.reduction import RC as _RC
n, q = 1024, 8380417
LWEP = {
 "ibbp-ternary":  LWE.Parameters(n=n, q=q, Xs=ND.Uniform(-1, 1), Xe=ND.Uniform(-1, 1), m=5 * n, tag="ibbp-ternary"),
 "ibbp-cbd-var1": LWE.Parameters(n=n, q=q, Xs=ND.CenteredBinomial(2), Xe=ND.CenteredBinomial(2), m=5 * n, tag="ibbp-cbd-var1"),
 "ibbp-cbd-var2": LWE.Parameters(n=n, q=q, Xs=ND.CenteredBinomial(4), Xe=ND.CenteredBinomial(4), m=5 * n, tag="ibbp-cbd-var2"),
 # ML-KEM as plain LWE.  m = n is the estimator's shipped convention; m = (k+1)*256 + n counts the ciphertext too
 # (public key k*256 samples; ciphertext k*256 + 256 samples under the other secret) and is NOT one LWE instance,
 # it is listed only to bound the effect of the sample count.
 "mlkem512":  schemes.Kyber512, "mlkem768": schemes.Kyber768, "mlkem1024": schemes.Kyber1024,
}
MODELS = {"MATZOV": _RC.MATZOV, "ADPS16-classical": _RC.ADPS16, "ADPS16-quantum": ADPS16 if False else __import__("estimator.reduction", fromlist=["ADPS16"]).ADPS16("quantum"),
          "Kyber-classical": _RC.Kyber, "GJ21": _RC.GJ21}
sig_fg = 1.17 * sqrt(q / (2 * n))
NTRUP = {
 "ibbp-ntru": NTRU.Parameters(n=n, q=q, Xs=ND.DiscreteGaussian(float(sig_fg)), Xe=ND.DiscreteGaussian(float(sig_fg)), m=n, ntru_type="circulant", tag="ibbp-ntru"),
 "falcon1024-skr": schemes.Falcon1024_SKR, "falcon512-skr": schemes.Falcon512_SKR,
}
class DH(_MZ):
    """MATZOV dual-hybrid with the sample count passed explicitly (the shipped optimiser leaves m = n)."""
    def __init__(self, m): self._m = m
    def cost(self, beta, params, m=None, **kw): return _MZ.cost(beta, params, m=self._m, **kw)
tasks = []
for p in LWEP:
    for mod in ("MATZOV", "ADPS16-classical", "ADPS16-quantum", "Kyber-classical"):
        tasks.append(("lwe", p, mod, None))
for p in ("ibbp-ternary", "ibbp-cbd-var1", "ibbp-cbd-var2"):
    for mod in ("MATZOV", "ADPS16-classical"):
        for m in (768, 896, 1024, 1152, 1280, 1536, 2048, 3072, 5120): tasks.append(("dh", p, mod, m))
for mod in ("MATZOV", "ADPS16-classical"):
    for m in (640, 768, 896, 1024, 1792): tasks.append(("dh", "mlkem768", mod, m))
for p in NTRUP:
    for mod in ("MATZOV", "ADPS16-classical", "ADPS16-quantum"): tasks.append(("ntru", p, mod, None))
if sys.argv[1] == "list": print(len(tasks)); sys.exit(0)
kind, p, mod, m = tasks[int(sys.argv[1])]
print("##### task", sys.argv[1], kind, p, mod, "m =", m, flush=True)
def show(k, v):
    b = v.get("beta", None); extra = " ".join("%s=%s" % (kk, v[kk]) for kk in ("eta", "d", "m", "zeta", "t", "p", "beta_") if kk in v)
    print("  %-16s log2rop %7.2f  beta %s  %s  log2mem %s" % (k, float(log(v["rop"], 2)), b, extra, ("%.1f" % float(log(v["mem"], 2))) if "mem" in v else "-"), flush=True)
if kind == "lwe":
    r = LWE.estimate(LWEP[p], red_cost_model=MODELS[mod], deny_list=("bkw", "arora-gb") if mod != "MATZOV" else (), quiet=True)
    for k, v in r.items(): show(k, v)
elif kind == "dh":
    show("dual_hybrid", DH(m)(LWEP[p], red_cost_model=MODELS[mod]))
else:
    r = NTRU.estimate(NTRUP[p], red_cost_model=MODELS[mod], quiet=True, catch_exceptions=False)
    for k, v in r.items(): show(k, v)
