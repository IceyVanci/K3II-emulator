
import sys, struct, collections, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
board=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
ranges=[]
def walk(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in ("ram","sram","boot_mirror"): continue
            walk(v)
    elif isinstance(o,list):
        for x in o: walk(x)
walk(board.get("devices",{}))
for d in (board.get("devices") or []):
    if isinstance(d,dict) and "base" in d and "size" in d:
        ranges.append((int(str(d["base"]),16) if isinstance(d["base"],str) else d["base"],
                       int(str(d["size"]),16) if isinstance(d["size"],str) else d["size"],
                       d.get("driver","?")))
print("板级建模设备 %d 个"%len(ranges))
def modeled(a):
    for b,s,dr in ranges:
        if b<=a<b+s: return dr
    for b,s,n in [(0x40000000,0x80000000,"dram"),(0xC0000000,0x10000,"sram")]:
        if b<=a<b+s: return n
    return None
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x40000000) or
            (0xF8000000<=v<0xFFFF0000))
lit=collections.Counter()
for a in range(0x02660000,0x02800000,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    if not ((w>>23)&1): continue
    p=a+8+(w & 0xFFF)
    if p<BASE or p>BASE+N-4: continue
    v=struct.unpack_from("<I",IMG,p-BASE)[0]
    if dev(v): lit[v]+=1
print("")
print("=== LV/显示相关模块 0x02660000-0x02800000 引用的设备地址 ===")
print("%-12s %-6s %s"%("地址","次数","建模情况"))
for v,n in lit.most_common(40):
    m=modeled(v)
    print("%-12s %-6d %s"%(("0x%08X"%v),n,("已建模: "+str(m)) if m else "**未建模**"))
