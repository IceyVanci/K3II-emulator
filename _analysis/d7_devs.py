
import json
d=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
for i,e in enumerate(d["devices"]):
    print("%2d  %-12s %-12s %-12s %-9s  keys=%s" % (
        i+1, e["driver"], e.get("name","-"), e["base"], e["size"],
        ",".join(k for k in e if k not in ("driver","name","base","size","evidence","force","self_clear"))))
