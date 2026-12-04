
# -*- coding: utf-8 -*-
import sys, os, json, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
bj = json.loads((ROOT/"k3ii"/"board"/"k3ii.json").read_text(encoding="utf-8"))
def hx(v):
    if isinstance(v, int): return "0x%08X" % v
    return str(v)
print("name:", bj.get("name"), "| image_base:", hx(bj.get("image_base")), "| reset_entry:", hx(bj.get("reset_entry")))
print("note:", str(bj.get("note"))[:120])
devs = bj["devices"]
print("devices:", len(devs), "| item keys:", list(devs[0].keys()))
for d in devs:
    nm = d.get("name") or d.get("id") or "?"
    print("  %-16s base=%-10s size=%-10s driver=%-12s status=%s"
          % (nm, hx(d.get("base")), hx(d.get("size")), str(d.get("driver"))[:12], d.get("status")))
