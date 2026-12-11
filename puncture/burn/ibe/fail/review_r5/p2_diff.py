#!/usr/bin/env python3
"""Compare: numbers printed in IBE_BURN.md 4b(e)/4c (typed in by hand below), the rerun of the repository scripts
(rerun/ibe/fail/*.json), the reviewer's re-evaluation of the same formulas (p2_compare.json) and the reviewer's
Part 1 bounds (p1_bounds2_frozen.json).  Prints a Markdown table; flags text values that are below (stronger than)
the computed value, i.e. rounded in the non-conservative direction."""
import json
fb = json.load(open("rerun/ibe/fail/fail_bound.json")); fm = json.load(open("rerun/ibe/fail/fail_mills.json")); me = json.load(open("p2_compare.json"))
p1 = {r["row"]: r for r in json.load(open("p1_bounds2_frozen.json"))}
K1, K4 = "k=1 (log2 forward, log2 E-1/C-1)", "k=4 (log2 forward, log2 E-1/C-1)"
# (label, text value, rerun value, own value)
rows = []
def add(lbl, txt, rr, own): rows.append((lbl, txt, rr, own))
add("4b(e) A one slot forward", -51.308, fb["A"]["k=1"]["log2 p_forward"], me["A"]["1"]["chernoff"][0])
add("4b(e) A one slot E-1/C-1", -51.207, fb["A"]["k=1"]["log2 p_E1C1"], me["A"]["1"]["chernoff"][1])
add("4b(e) A four slots", -195.59, fb["A"]["k=4"]["log2 p_E1C1"], me["A"]["4"]["chernoff"][1])
add("4b(e) A two slots", -100.75, fb["A"]["k=2"]["log2 p_E1C1"], None)
add("4b(e) A three slots", -148.83, fb["A"]["k=3"]["log2 p_E1C1"], None)
add("4b(e) A lambda=1/22000 forward", -51.3000, fb["A"]["Ng: lambda = 1/22000, log2 p_forward"], None)
add("4b(e) A lambda=1/22000 transfer", -51.2000, fb["A"]["Ng: after transfer"], None)
add("4b(e) A exact V forward", -51.350, fb["A"]["exact law of V"]["k=1"]["log2 p_forward"], p1["A"]["log2"]["wc"]["chernoff_p1"])
add("4b(e) A exact V transfer", -51.249, fb["A"]["exact law of V"]["k=1"]["log2 p_E1C1"], None)
add("4b(e) B one slot forward", -27.577, fb["B"]["k=1"]["log2 p_forward"], me["B"]["1"]["chernoff"][0])
add("4b(e) B one slot E-1/C-1", -27.523, fb["B"]["k=1"]["log2 p_E1C1"], me["B"]["1"]["chernoff"][1])
add("4b(e) B four slots", -108.40, fb["B"]["k=4"]["log2 p_E1C1"], me["B"]["4"]["chernoff"][1])
add("4b(e) B heuristic", -56.9, fb["B"]["HEURISTIC (rh uniform, coordinates independent) k=1"]["log2 p_forward"], p1["B"]["log2"]["unif"]["chernoff_p1"])
add("4b(e) C one slot forward", -39.669, fb["C"]["k=1"]["log2 p_forward"], me["C"]["1"]["chernoff"][0])
add("4b(e) C one slot E-1/C-1", -39.591, fb["C"]["k=1"]["log2 p_E1C1"], me["C"]["1"]["chernoff"][1])
add("4b(e) C four slots", -145.91, fb["C"]["k=4"]["log2 p_E1C1"], me["C"]["4"]["chernoff"][1])
add("4b(e) C heuristic", -51.4, fb["C"]["HEURISTIC (rh uniform, coordinates independent) k=1"]["log2 p_forward"], p1["C"]["log2"]["unif"]["chernoff_p1"])
for tag, lbl, ch, ml in (("A", "4c(c) A", -51.208, -55.573), ("B", "4c(c) B", -27.524, -31.608), ("B-low", "4c(c) ternary low", -42.873, -47.181),
                         ("D-nearest", "4c(c) var1 du22 nearest", -25.756, -29.767), ("D", "4c(c) var1 du22 low", -35.957, -40.122),
                         ("C", "4c(c) C", -39.592, -43.620), ("C-low", "4c(c) C low", -25.306, -29.189),
                         ("E", "4c(d) var1 dv3", -35.410, -39.576), ("F", "4c(d) ternary dv3 low", -29.213, -33.314),
                         ("F-nearest", "4c(d) ternary dv3 nearest", -17.868, -21.740), ("G", "4c(d) var1 du22 dv3 low", -24.135, -28.099)):
    add(lbl + " Chernoff", ch, fm[tag][K1]["Chernoff (4b)"][1], me[tag]["1"]["chernoff"][1])
    add(lbl + " Gaussian tail", ml, fm[tag][K1]["Gaussian tail"][1], me[tag]["1"]["mills"][1])
for tag, lbl, v in (("E", "4c(d) var1 dv3", -152.92), ("F", "4c(d) ternary dv3 low", -130.11), ("F-nearest", "4c(d) ternary dv3 nearest", -85.98), ("G", "4c(d) var1 du22 dv3 low", -109.10)):
    add(lbl + " four slots Gaussian", v, fm[tag][K4]["Gaussian tail"][1], me[tag]["4"]["mills"][1])
print("| Item | Text | Rerun of repository script | Reviewer's code | Text stronger than computed? |\n|---|---|---|---|---|")
for lbl, txt, rr, own in rows:
    print("| %s | %s | %.5f | %s | %s |" % (lbl, txt, rr, "-" if own is None else "%.5f" % own, "yes, by %.5f" % (rr - txt) if txt < rr - 1e-9 else "no"))
print("\nGain of the Gaussian tail over Chernoff (bits, one slot, after transfer):")
print(", ".join("%s %.3f" % (t, fm[t][K1]["Chernoff (4b)"][1] - fm[t][K1]["Gaussian tail"][1]) for t in fm if isinstance(fm[t], dict)))
print("\n| Row | Part 1 (reviewer, frozen) forward p1 Chernoff / sharp | repository forward p1 Chernoff / Gaussian | Part 1 real p1 / p4 (sharp) | repository-formula real p1 / p4 (Gaussian tail, reviewer's code) |\n|---|---|---|---|---|")
for t in ("A", "B", "B-low", "D-nearest", "D", "E", "F", "C"):
    w = p1[t]["log2"]["wc"]; r = p1[t]["real_log2"]
    print("| %s | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f |" % (t, w["chernoff_p1"], w["sharp_p1"], fm[t][K1]["Chernoff (4b)"][0], fm[t][K1]["Gaussian tail"][0],
          r["sharp_p1"], r["sharp_p4"], me[t]["1"]["mills"][1], me[t]["4"]["mills"][1]))
