
import sys, json
sys.path.insert(0, ".")
from k3ii.cli.audit import audit
img = open("_analysis/p0_image.bin","rb").read()
d = audit(img, 400000)
json.dump(d, open("_analysis/audit_400k.json","w",encoding="utf-8"), indent=1, ensure_ascii=True)
print(d["stats"])
print("console:", repr(d["console"][:120]))
print("poll_like:", len(d["poll_like"]))
for r in d["poll_like"][:12]:
    print("  ", r["device"], r["off"], "reads=%d writes=%d r=%s" % (r["reads"], r["writes"], r["r_values"]))
print("top sites:")
for s in d["top_sites"][:8]: print("  ", s)
print("ddr offsets:")
for r in d["offsets"]:
    if "ddr" in r["device"]:
        print("   %-12s %s r=%d w=%d vals=%s" % (r["device"], r["off"], r["reads"], r["writes"], r["r_values"]))
