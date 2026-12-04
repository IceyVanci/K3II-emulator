
import json
d=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
print("## devices")
for i,x in enumerate(d["devices"]):
    print("| %d | %s | %s | %s | %s |" % (i+1, x["driver"], x["base"], x["size"], x.get("evidence","")[:60]))
print()
print("## other regions")
for k in ("ram","sram","boot_mirror"):
    for x in d.get(k,[]):
        print("| %s | %s | %s | %s |" % (k, x["name"], x["base"], x["size"]))
print()
for k,v in d.items():
    if k not in ("devices","ram","sram","boot_mirror","name","note","image_base","reset_entry"):
        print("extra key:", k, "=", str(v)[:120])
