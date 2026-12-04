
import json, struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
d=json.load(open('k3ii/board/k3ii.json',encoding='utf-8'))
devs=[(e['driver'],int(e['base'],16)) for e in d['devices']]
words=[struct.unpack_from("<I",IMG,o)[0] for o in range(0,N-3,4)]
idx=collections.defaultdict(list)
for i,w in enumerate(words):
    v=w & ~1
    idx[v].append(BASE+i*4)
print("%-14s %-12s %-6s %s"%("driver","base","refs","referencing 64K regions (literal pool location)"))
for name,base in devs:
    refs=idx.get(base,[])
    regs=collections.Counter("0x%05X"%((a)>>16) for a in refs)
    print("%-14s 0x%08X %-6d %s"%(name,base,len(refs),dict(regs.most_common(6))))
