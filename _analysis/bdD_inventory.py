
import json, struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
d=json.load(open('k3ii/board/k3ii.json',encoding='utf-8'))
mapped=[]
for e in d['devices']:
    b=int(e['base'],16); s=int(e['size'],16)
    mapped.append((b,b+s,e['driver']))
def inmap(v):
    for lo,hi,nm in mapped:
        if lo<=v<hi: return nm
    return None
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
found=collections.defaultdict(list)
for a in range(BASE,BASE+N-8,4):
    o=a-BASE
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    if not ((w>>23)&1): continue
    lit=a+8+(w & 0xFFF)
    lo=lit-BASE
    if lo<0 or lo>N-4: continue
    v=struct.unpack_from("<I",IMG,lo)[0]
    if dev(v) and (v & 0xFFF)==0: found[v].append(a)
rows=[]
for v in sorted(found):
    sites=found[v]
    regs=collections.Counter("0x%05X"%(s>>16) for s in sites)
    rows.append({"base":"0x%08X"%v,"refs":len(sites),
                 "board":inmap(v) or "",
                 "regions":" ".join("0x%05X"%int(r,16) for r,_ in regs.most_common(4))})
json.dump(rows,open("_analysis/device_bases.json","w"),indent=0)
un=[r for r in rows if not r["board"]]
print("总设备基址（页对齐、被 ldr 载入）: %d，其中不在板级表里的: %d"%(len(rows),len(un)))
print("")
print("=== 不在板级表里的（= 固件知道但我们没建模的硬件）===")
for r in sorted(un,key=lambda x:-x["refs"]):
    print("%-12s refs=%-4d 引用代码区 %s"%(r["base"],r["refs"],r["regions"]))
