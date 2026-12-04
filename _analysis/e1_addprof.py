
import json
path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
n=0
for e in d["devices"]:
    name=e.get("name")
    if name=="ddrreg":
        e["profiles"]={
            "ready-forced": {},
            "ready-not-forced": {"force": {}}
        }
        e["profile"]="ready-forced"
        e["unknowns"]=e["unknowns"]+[
            "『+0x24 bit0 恒为 1』是本模型给的，真机是否如此未验证；可用 profile ready-not-forced 对照"]
        n+=1
    if name=="imgproc0":
        e["profiles"]={
            "busy-self-clear": {},
            "busy-sticky": {"self_clear": {}}
        }
        e["profile"]="busy-self-clear"
        e["unknowns"]=e["unknowns"]+[
            "忙位自清零是本模型给的；可用 profile busy-sticky 对照"]
        n+=1
open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("已给 %d 个设备加 profiles" % n)
for e in d["devices"]:
    if e.get("profiles"):
        print("  %-10s profile=%-18s 可选=%s" % (e["name"], e.get("profile"), sorted(e["profiles"])))
