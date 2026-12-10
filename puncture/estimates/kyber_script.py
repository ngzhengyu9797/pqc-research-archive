# Run inside a checkout of https://github.com/pq-crystals/security-estimates (core-SVP, primal and dual).
from MLWE_security import *
for m, name in [(3, "LWE{3,3,1}: one pool key, 3 ring samples"),
                (4, "ML-KEM-768 ciphertext, 4 ring samples (reference)"),
                (7, "LWE{7,3,1}: four-slot ciphertext, 7 ring samples")]:
    print(name)
    print(MLWE_summarize_attacks(MLWEParameterSet(256, 3, m, 2, 3329)))
