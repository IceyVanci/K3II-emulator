
import sys, json
sys.path.insert(0, ".")
d = json.load(open("_analysis/audit_current.json", encoding="utf-8"))
print("usio offsets:")
for r in d["offsets"]:
    if r["device"] == "usio":
        print("   %s r=%d w=%d r_vals=%s w_vals=%s" % (r["off"], r["reads"], r["writes"], r["r_values"], r["w_values"]))
