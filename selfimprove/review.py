#!/usr/bin/env python3
"""Estimator pass: re-estimate every family member under the current attack model and,
if the cheapest member meeting the targets differs from the published suite, write an
UNSIGNED proposal to the staging directory for human review. This script never signs
and never touches the signing key; see approve.py."""
import json, os, sys, contextlib, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ext", "security-estimates"))
from math import sqrt
from MLWE_security import MLWE_optimize_attack, LWE_primal_cost
from model_BKZ import svp_classical

def load(name):
    with open(os.path.join(HERE, name)) as f:
        return json.load(f)

def blocksize(p, cache):
    """BKZ block size the primal attack needs; independent of the sieving exponent."""
    key = "%(n)d-%(k)d-%(eta)d-%(q)d" % p
    if key not in cache:
        with contextlib.redirect_stdout(io.StringIO()):
            _, b, _ = MLWE_optimize_attack(p["q"], p["n"] * p["k"], p["n"] * (p["k"] + 1),
                                           sqrt(p["eta"] / 2.0), LWE_primal_cost, svp_classical, verbose=False)
        cache[key] = b
    return cache[key]

def main(pub_dir, staging_dir):
    fam, model = load("family.json"), load("attack_model.json")
    cache_path = os.path.join(HERE, "blocksize_cache.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    lattice = None
    for p in fam["lattice"]:
        b = blocksize(p, cache)
        c, q = model["sieve_exponent_classical"] * b, model["sieve_exponent_quantum"] * b
        ok = c >= model["target_lattice_classical_bits"] and q >= model["target_lattice_quantum_bits"]
        print("%-12s block %4d  classical %6.1f  quantum %6.1f  %s" % (p["name"], b, c, q, "ok" if ok else "below target"))
        if ok and lattice is None:
            lattice = dict(name=p["name"], classical_bits=round(c, 1), quantum_bits=round(q, 1))
    json.dump(cache, open(cache_path, "w"))
    code = None
    for p in fam["code"]:
        bits = p["nominal_bits"] - model["code_loss_bits"]
        if bits >= model["target_code_bits"] and code is None:
            code = dict(name=p["name"], bits=bits)
    if lattice is None or code is None:
        print("REVIEW NEEDED: no member meets the targets; the family is exhausted")
        return 3
    cur = os.path.join(pub_dir, "manifest.json")
    prev = json.load(open(cur)) if os.path.exists(cur) else {"version": 0}
    if prev.get("lattice", {}).get("name") == lattice["name"] and prev.get("code", {}).get("name") == code["name"]:
        print("no change; published suite stays at version", prev["version"])
        return 0
    os.makedirs(staging_dir, exist_ok=True)
    prop = {"version": prev["version"] + 1, "lattice": lattice, "code": code, "attack_model": model}
    with open(os.path.join(staging_dir, "proposal.json"), "w") as f:
        json.dump(prop, f, sort_keys=True)
    print("REVIEW NEEDED: proposal for version %d staged, NOT published: %s + %s" % (prop["version"], lattice["name"], code["name"]))
    return 10

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
