
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
s=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
ds=s["devices"]
ds=ds if isinstance(ds,list) else list(ds.values())
tot=0
for d in ds:
    b=int(d["base"],16) if isinstance(d["base"],str) else d["base"]
    z=int(d["size"],16) if isinstance(d["size"],str) else d["size"]
    if b in (0x20070000,0x20800000,0x20830000):
        print("%-12s base=0x%08X size=0x%X end=0x%08X"%(d["driver"],b,z,b+z))
        tot+=z
print("三段合计 = 0x%X （原记录 0x810000）"%tot)
print("设备数 =",len(ds))
