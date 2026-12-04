
import sys, json
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True)
c.router.track_sites=True
c.timer_enable=True
c.run(max_ins=20_000_000)

path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
bybase={int(e["base"],0): e for e in d["devices"]}

def fmt(s):
    return ["0x%08X" % pc for pc in sorted(s)[:8]]

unmatched=[]
rows=[]
for dev in c.router.devices:
    e=bybase.get(dev.base)
    if e is None:
        unmatched.append((dev.name, hex(dev.base))); continue
    prod=c.router.write_sites.get(dev.name,set())
    cons=c.router.read_sites.get(dev.name,set())
    e["producerPcs"]=fmt(prod)
    e["consumerPcs"]=fmt(cons)
    e["producerPcCount"]=len(prod)
    e["consumerPcCount"]=len(cons)
    rows.append((e.get("name") or e["driver"], len(prod), len(cons)))

open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("未匹配到板级条目的设备:", unmatched if unmatched else "(无)")
print("%-12s %-8s %-8s" % ("device","prodAll","consAll"))
for r in sorted(rows,key=lambda x:-(x[1]+x[2])):
    print("%-12s %-8d %-8d" % r)
noprod=[r[0] for r in rows if r[1]==0]
nocons=[r[0] for r in rows if r[2]==0]
print()
print("20M 处没有任何写方的设备:", noprod)
print("20M 处没有任何读方的设备:", nocons)
