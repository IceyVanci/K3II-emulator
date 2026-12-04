
import sys, json
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True,track_pages=False)
c.router.track_sites=True
c.timer_enable=True
c.run(max_ins=20_000_000)

path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
by={}
for e in d["devices"]:
    by[e.get("name") or e["driver"]]=e

def fmt(s):
    return ["0x%08X" % pc for pc in sorted(s)[:8]]

rows=[]
for dev in c.router.devices:
    e=by.get(dev.name)
    if e is None:
        print("!! 设备 %s 不在 board json 里" % dev.name); continue
    prod=fmt(c.router.write_sites.get(dev.name,set()))
    cons=fmt(c.router.read_sites.get(dev.name,set()))
    e["producerPcs"]=prod
    e["consumerPcs"]=cons
    rows.append((dev.name, len(prod), len(cons), len(c.router.write_sites.get(dev.name,set())),
                 len(c.router.read_sites.get(dev.name,set()))))

open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("%-12s %-8s %-8s %-8s %-8s" % ("device","prod","cons","prodAll","consAll"))
for r in sorted(rows, key=lambda x:-(x[3]+x[4])):
    print("%-12s %-8d %-8d %-8d %-8d" % r)
missing=[r[0] for r in rows if r[3]==0 and r[4]==0]
print()
print("既没有 producer 也没有 consumer 的设备:", missing if missing else "(无)")
only_w=[r[0] for r in rows if r[3]>0 and r[4]==0]
print("只写不读的设备:", only_w)
