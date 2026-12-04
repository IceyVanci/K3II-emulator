
"""补全板级 producerPcs/consumerPcs：跑 20M，按设备收集读写点。

为什么用 track_sites：Router 已经有这个开关（默认关，因为会给每条访问加一次
reg_read）。这里只在离线补全时打开，不影响任何基线运行。
"""
import sys, json, io
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu

IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
c.router.track_sites=True
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("跑完 stop=%s ins=%d"%(st["stop_reason"],st["instructions"]), flush=True)

prod={}; cons={}
for d in c.router.devices:
    w=sorted(c.router.write_sites.get(d.name,()))
    r=sorted(c.router.read_sites.get(d.name,()))
    prod[d.name]=["0x%08X"%x for x in w]
    cons[d.name]=["0x%08X"%x for x in r]
    print("  %-14s 写点 %3d  读点 %3d"%(d.name,len(w),len(r)))

p="k3ii/board/k3ii.json"
board=json.loads(io.open(p,encoding="utf-8").read())
changed=0
for e in board["devices"]:
    nm=e.get("name") or e["driver"]
    if nm in prod:
        before=(len(e.get("producerPcs") or []), len(e.get("consumerPcs") or []))
        # 只在原先是空的时候填，避免覆盖已有的、基于更长窗口采集的数据
        if not e.get("producerPcs") and prod[nm]:
            e["producerPcs"]=prod[nm]; e["producerPcCount"]=len(prod[nm])
        if not e.get("consumerPcs") and cons[nm]:
            e["consumerPcs"]=cons[nm]; e["consumerPcCount"]=len(cons[nm])
        after=(len(e.get("producerPcs") or []), len(e.get("consumerPcs") or []))
        if before!=after:
            changed+=1
            print("  补全 %-14s 写 %d→%d  读 %d→%d"%(nm,before[0],after[0],before[1],after[1]))
io.open(p,"w",encoding="utf-8",newline="\n").write(json.dumps(board,ensure_ascii=False,indent=2)+"\n")
print("改动了 %d 个设备条目"%changed)