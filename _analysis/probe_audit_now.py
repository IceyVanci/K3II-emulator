
import sys, json, collections
sys.path.insert(0, ".")
from k3ii.cli.audit import audit
img = open("_analysis/p0_image.bin","rb").read()
d = audit(img, 4_000_000)
json.dump(d, open("_analysis/audit_current.json","w",encoding="utf-8"), indent=1, ensure_ascii=False)
print(d["stats"])
print("poll_like:", len(d["poll_like"]))
for r in d["poll_like"][:8]:
    print("   %-10s %s reads=%d r=%s" % (r["device"], r["off"], r["reads"], r["r_values"]))
print()
per = collections.Counter()
for r in d["offsets"]:
    per[r["device"]] += r["reads"] + r["writes"]
print("device access totals:")
for k, v in per.most_common():
    print("   %-14s %d" % (k, v))
