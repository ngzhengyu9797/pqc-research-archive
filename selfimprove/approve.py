#!/usr/bin/env python3
"""Human approval gate: show the staged proposal, require the reviewer to type the
exact confirmation, then sign and publish. The only place the signing key is used."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def main(staging_dir, pub_dir, sk_path, approver):
    path = os.path.join(staging_dir, "proposal.json")
    if not os.path.exists(path):
        print("nothing staged"); return 1
    prop = json.load(open(path))
    cur = os.path.join(pub_dir, "manifest.json")
    prev = json.load(open(cur)) if os.path.exists(cur) else {"version": 0}
    if prop["version"] != prev["version"] + 1:
        print("stale proposal: version %d does not follow published %d" % (prop["version"], prev["version"])); return 1
    print("Proposal version %d" % prop["version"])
    print("  current : %s + %s" % (prev.get("lattice", {}).get("name", "none"), prev.get("code", {}).get("name", "none")))
    print("  proposed: %s (%.1f classical / %.1f quantum bits) + %s (%d bits nominal)" % (
        prop["lattice"]["name"], prop["lattice"]["classical_bits"], prop["lattice"]["quantum_bits"], prop["code"]["name"], prop["code"]["bits"]))
    print("  attack model:", json.dumps(prop["attack_model"], sort_keys=True))
    want = "approve %d" % prop["version"]
    answer = input('Type "%s" to sign and publish, anything else to reject: ' % want).strip()
    if answer != want:
        os.rename(path, path + ".rejected")
        print("REJECTED by %s; nothing signed" % approver); return 1
    prop["approved_by"] = approver
    os.makedirs(pub_dir, exist_ok=True)
    tmp = cur + ".tmp"
    with open(tmp, "w") as f:
        json.dump(prop, f, sort_keys=True)
    subprocess.check_call([os.path.join(HERE, "manifest_tool"), "sign", tmp, sk_path, cur + ".sig"])
    os.replace(tmp, cur)
    os.remove(path)
    print("APPROVED by %s; version %d signed and published" % (approver, prop["version"]))
    return 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
