# N = 2048 feasibility estimates for IBE_BURN.md (2026-12-13, second run; same conventions as est.sage).  malb/lattice-estimator pinned at 67e4e7d, mounted at /le.
# usage: sage est2048.sage <task index> | sage est2048.sage list
# Every task prints one block; run all tasks with run_est.sh est2048.  Plain (unstructured) LWE / NTRU models throughout.
import sys; sys.path.insert(0, "/le")
from estimator import *
from estimator.lwe_dual import MATZOV as _MZ
from estimator.reduction import RC as _RC
n = 2048
LWEP = {"mlkem768": schemes.Kyber768}; NTRUP = {}
CHI = {"ternary": ND.Uniform(-1, 1), "cbd-var1": ND.CenteredBinomial(2), "cbd-var2": ND.CenteredBinomial(4)}
for q in (16760833, 8380417):
    for c in CHI: LWEP["n2048-q%d-%s" % (q, c)] = LWE.Parameters(n=n, q=q, Xs=CHI[c], Xe=CHI[c], m=5 * n, tag="n2048-q%d-%s" % (q, c))
    sg = float(1.17 * sqrt(q / (2 * n)))
    NTRUP["n2048-q%d-ntru" % q] = NTRU.Parameters(n=n, q=q, Xs=ND.DiscreteGaussian(sg), Xe=ND.DiscreteGaussian(sg), m=n, ntru_type="circulant", tag="n2048-q%d-ntru" % q)
MODELS = {"MATZOV": _RC.MATZOV, "ADPS16-classical": _RC.ADPS16, "ADPS16-quantum": __import__("estimator.reduction", fromlist=["ADPS16"]).ADPS16("quantum")}
class DH(_MZ):
    """MATZOV dual-hybrid with the sample count passed explicitly (the shipped optimiser leaves m = n)."""
    def __init__(self, m): self._m = m
    def cost(self, beta, params, m=None, **kw): return _MZ.cost(beta, params, m=self._m, **kw)
tasks = []
for p in LWEP:
    if p == "mlkem768": continue
    for mod in MODELS: tasks.append(("lwe", p, mod, None))
for q in (16760833, 8380417):
    for mod in MODELS:
        for m in (1536, 1792, 2048, 2304, 2560): tasks.append(("dh", "n2048-q%d-cbd-var1" % q, mod, m))
for mod in MODELS:
    for m in (512, 576, 640, 704, 768): tasks.append(("dh", "mlkem768", mod, m))
for p in NTRUP:
    for mod in MODELS: tasks.append(("ntru", p, mod, None))
if sys.argv[1] == "list": print(len(tasks)); sys.exit(0)
kind, p, mod, m = tasks[int(sys.argv[1])]
print("##### task", sys.argv[1], kind, p, mod, "m =", m, flush=True)
def show(k, v):
    b = v.get("beta", None); extra = " ".join("%s=%s" % (kk, v[kk]) for kk in ("eta", "d", "m", "zeta", "t", "p", "beta_") if kk in v)
    print("  %-16s log2rop %7.2f  beta %s  %s  log2mem %s" % (k, float(log(v["rop"], 2)), b, extra, ("%.1f" % float(log(v["mem"], 2))) if "mem" in v else "-"), flush=True)
if kind == "lwe":
    r = LWE.estimate(LWEP[p], red_cost_model=MODELS[mod], deny_list=("bkw", "arora-gb", "bdd_mitm_hybrid"), quiet=True)
    for k, v in r.items(): show(k, v)
elif kind == "dh":
    show("dual_hybrid", DH(m)(LWEP[p], red_cost_model=MODELS[mod]))
else:
    r = NTRU.estimate(NTRUP[p], red_cost_model=MODELS[mod], quiet=True, deny_list=("dsd",))   # dsd: n above the estimator's cache limit
    for k, v in r.items(): show(k, v)
