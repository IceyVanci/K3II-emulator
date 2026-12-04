
import sys, json
sys.path.insert(0, ".")
b = json.load(open("k3ii/board/k3ii.json", encoding="utf-8"))
print("devices:", len(b["devices"]))
for d in b["devices"]:
    if d["base"].startswith("0x2") or d["base"].startswith("0xC6") or d["base"].startswith("0xC7"):
        print("  %-10s %s size=%s force=%s" % (d.get("name"), d["base"], d["size"], d.get("force")))
