# Estimate (not measurement): core-SVP for a perfectly correct ML-KEM-shaped scheme (CBD1 secrets/noise, worst-case noise < q/4).
import sys, io, contextlib
sys.path.insert(0, '.')
from MLWE_security import MLWE_summarize_attacks, MLWEParameterSet
def sec(n, l, eta, q):
    f = io.StringIO()
    with contextlib.redirect_stdout(f): MLWE_summarize_attacks(MLWEParameterSet(n, l, l+1, eta, q))
    return ' | '.join(x.strip() for x in f.getvalue().splitlines() if 'rimal' in x or 'ual' in x)
for name, l, eta, q in [("ML-KEM-768", 3, 2, 3329), ("rank 3, CBD1, q=7681", 3, 1, 7681), ("rank 4, CBD1, q=12289", 4, 1, 12289), ("rank 4, CBD1, q=7681 (NOT perfect: worst case 2049 > q/4)", 4, 1, 7681)]:
    wc = 2 * l * 256 + 1
    print(f"{name}: worst-case noise {wc if eta==1 else 'n/a'} vs q/4 = {q//4}"); print("   ", sec(256, l, eta, q))
