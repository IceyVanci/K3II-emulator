import json, collections

META = json.load(open("_analysis/_meta0b.json", encoding="utf-8"))

path = "k3ii/board/k3ii.json"
d = json.load(open(path, encoding="utf-8"))

order = ["driver", "name", "base", "size", "status", "unknowns",
         "nextValidation", "force", "self_clear", "evidence"]
missing = []
for e in d["devices"]:
    key = e.get("name") or e["driver"]
    m = META.get(key)
    if m is None:
        missing.append(key)
        continue
    e["status"] = m[0]
    e["unknowns"] = m[1]
    e["nextValidation"] = m[2]
    newblk = {k: e[k] for k in order if k in e}
    for k in e:
        if k not in newblk:
            newblk[k] = e[k]
    e.clear(); e.update(newblk)
if missing:
    raise SystemExit("缺少元数据的设备: %s" % missing)

open(path, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("已为 %d 个设备写入 status/unknowns/nextValidation" % len(d["devices"]))
c = collections.Counter(e["status"] for e in d["devices"])
for k, v in c.items():
    print("  %-12s %d" % (k, v))