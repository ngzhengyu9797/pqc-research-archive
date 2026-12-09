#!/usr/bin/env python3
"""Client side.
  update MANIFEST SIG PK STATE : accept a suite only if it is signed by the root key, names
                                 algorithms from the built-in family, records an approver,
                                 and is newer than the last accepted version (no rollback).
  run STATE [N]                : run the dual KEM with the accepted suite and show which one was used."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def update(manifest, sig, pk, state):
    if not os.path.exists(sig) or subprocess.call([os.path.join(HERE, "manifest_tool"), "verify", manifest, pk, sig]) != 0:
        return "REJECTED: missing or bad signature"
    man = json.load(open(manifest))
    fam = json.load(open(os.path.join(HERE, "family.json")))
    if man["lattice"]["name"] not in [p["name"] for p in fam["lattice"]] or man["code"]["name"] not in [p["name"] for p in fam["code"]]:
        return "REJECTED: suite is not in the built-in family"
    if not man.get("approved_by"):
        return "REJECTED: no approver recorded"
    last = json.load(open(state))["version"] if os.path.exists(state) else 0
    if man["version"] <= last:
        return "REJECTED: version %d is not newer than %d" % (man["version"], last)
    json.dump({"version": man["version"], "lattice": man["lattice"]["name"], "code": man["code"]["name"]}, open(state, "w"))
    return "ACCEPTED version %d: %s + %s (approved by %s)" % (man["version"], man["lattice"]["name"], man["code"]["name"], man["approved_by"])

def run(state, n="500"):
    if not os.path.exists(state):
        print("no accepted suite; refusing to run"); return 1
    st = json.load(open(state))
    return subprocess.call([os.path.join(HERE, "..", "dualkem", "dualkem"), st["lattice"], st["code"], str(st["version"]), n])

if __name__ == "__main__":
    if sys.argv[1] == "update":
        r = update(*sys.argv[2:6]); print(r); sys.exit(0 if r.startswith("ACCEPTED") else 1)
    sys.exit(run(*sys.argv[2:4]))
