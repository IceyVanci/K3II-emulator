
# -*- coding: utf-8 -*-
"""gpio_xref2.py - 干净版：只保留 ARM 'LDR'（非 LDRB）与 Thumb32 LDR 物化的常量值。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4"); half=np.frombuffer(data, dtype="<u2")
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None

sites=[]
isl=((words & np.uint32(0x0F1F0000))==np.uint32(0x051F0000))
for i in np.nonzero(isl)[0]:
    i=int(i); w=int(words[i]); site=BASE+i*4
    if (w>>22)&1: continue          # 排除 LDRB
    imm=w & 0xFFF
    slot=(site+8+(imm if (w>>23)&1 else -imm)) & ~3
    sites.append((site, slot))
for i in np.nonzero(half==np.uint16(0xF8DF))[0]:
    i=int(i)
    if i+1<len(half):
        site=BASE+i*2
        sites.append((site, ((site+4)&~3)+(int(half[i+1])&0xFFF)))

valmap=collections.defaultdict(list)
for (site, slot) in sites:
    v=rd32(slot)
    if v is not None: valmap[v].append(site)

RANGES={
 "A) 0x30000000..0x3003FFFF  (目标区)":(0x30000000,0x3003FFFF),
 "B) 0x20000000..0x2087FFFF  (A9 片上)":(0x20000000,0x2087FFFF),
 "C) 0x20A00000..0x20CFFFFF  (A9 片上2)":(0x20A00000,0x20CFFFFF),
 "G) 0x30010000..0x30010FFF":(0x30010000,0x30010FFF),
 "H) 0x30010400..0x300104FF":(0x30010400,0x300104FF),
 "I) 0x30011000..0x30014FFF":(0x30011000,0x30014FFF),
 "J) 0x30018000..0x30018FFF":(0x30018000,0x30018FFF),
 "K) 0x30020000..0x3002FFFF":(0x30020000,0x3002FFFF),
}
for name,(lo,hi) in RANGES.items():
    ts=sorted([v for v in valmap if lo<=v<=hi])
    print("\n===== %s : LDR 物化常量 %d 个 =====" % (name,len(ts)))
    for v in ts:
        ss=sorted(valmap[v])
        print("   0x%08X  x%-3d  %s" % (v,len(ss)," ".join("0x%08X"%s for s in ss[:8])+(" ..." if len(ss)>8 else "")))

# 高段：按页聚合，只列被 >=1 个 ARM LDR 物化的
for name,(lo,hi) in {"D) 0xD0000000..0xDFFFFFFF":(0xD0000000,0xDFFFFFFF),
                     "E) 0xF0000000..0xFFFFFFFF":(0xF0000000,0xFFFFFFFF)}.items():
    ts=sorted([v for v in valmap if lo<=v<=hi])
    print("\n===== %s : LDR 物化常量 %d 个 =====" % (name,len(ts)))
    pg=collections.Counter(v & 0xFFFFF000 for v in ts)
    print("   页分布: " + "  ".join("0x%08X:x%d"%(p,c) for p,c in pg.most_common(25)))
    for v in ts[:120]:
        ss=sorted(valmap[v])
        print("   0x%08X  x%-3d  %s" % (v,len(ss)," ".join("0x%08X"%s for s in ss[:6])+(" ..." if len(ss)>6 else "")))
    if len(ts)>120: print("   ...（共 %d 个，见文件）" % len(ts))

# 0x3001xxxx / 0x3000xxxx 精确
print("\n===== 0x30010000 / 0x30010434 相关 =====")
for t in (0x30010000,0x30010400,0x30010404,0x30010408,0x3001040C,0x30010410,0x30010430,0x30010434):
    occ=[BASE+int(i)*4 for i in np.nonzero(words==np.uint32(t))[0]]
    ld=sorted(valmap.get(t,[]))
    print("  0x%08X: 字面量池出现 %d 处 %s | LDR 站点 %d %s"
          % (t,len(occ)," ".join("0x%08X"%a for a in occ[:8]),len(ld)," ".join("0x%08X"%a for a in ld[:8])))
