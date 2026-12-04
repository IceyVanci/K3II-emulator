
# -*- coding: utf-8 -*-
"""gpio_xref.py - 修正版物化扫描（索引 LDR 读到的"值"）+ BL/vtable 引用索引

修正点：pc 相对 LDR 加载的是"字面量池槽"里的值，所以要把 [槽] 读出来才是真正被物化的常量。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4"); half=np.frombuffer(data, dtype="<u2")
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None

# ---- 1. ARM LDR(pc) 站点 ----
sites=[]   # (site, slot, mode)
isl=((words & np.uint32(0x0F1F0000))==np.uint32(0x051F0000))
for i in np.nonzero(isl)[0]:
    i=int(i); w=int(words[i]); site=BASE+i*4
    imm=w & 0xFFF
    slot=site+8+(imm if (w>>23)&1 else -imm)
    sites.append((site, slot & ~3, "ARM", "LDRB" if (w>>22)&1 else "LDR"))
for i in np.nonzero((half & np.uint16(0xF800))==np.uint16(0x4800))[0]:
    i=int(i); site=BASE+i*2
    sites.append((site, ((site+4)&~3)+ (int(half[i])&0xFF)*4, "THUMB","T16LDR"))
for i in np.nonzero(half==np.uint16(0xF8DF))[0]:
    i=int(i)
    if i+1<len(half):
        site=BASE+i*2
        sites.append((site, ((site+4)&~3)+(int(half[i+1])&0xFFF), "THUMB","T32LDR"))

valmap=collections.defaultdict(list)   # 值 -> [(site, mode, kind)]
for (site, slot, mode, kind) in sites:
    v=rd32(slot)
    if v is None: continue
    valmap[v].append((site, mode, kind))

# ---- 2. movw/movt ----
mv=collections.defaultdict(list)
mw={}; mt={}
for i in np.nonzero((words & np.uint32(0x0FF00000))==np.uint32(0x03000000))[0]:
    i=int(i); w=int(words[i]); rd=(w>>12)&0xF
    mw.setdefault(rd,[]).append((BASE+i*4, ((w>>16)&0xF)<<12 | (w&0xFFF)))
for i in np.nonzero((words & np.uint32(0x0FF00000))==np.uint32(0x03400000))[0]:
    i=int(i); w=int(words[i]); rd=(w>>12)&0xF
    mt.setdefault(rd,[]).append((BASE+i*4, ((w>>16)&0xF)<<12 | (w&0xFFF)))
for rd,l in mw.items():
    if isinstance(rd,int):
        for (sa,lo) in l:
            for (sb,hi) in mt.get(rd,[]):
                if 0<sb-sa<=0x40 and (sb-sa)%4==0: mv[(hi<<16)|lo].append((sa,sb,"ARM"))

RANGES={
 "A) 0x30000000..0x3003FFFF":(0x30000000,0x3003FFFF),
 "B) 0x20000000..0x2087FFFF":(0x20000000,0x2087FFFF),
 "C) 0x20A00000..0x20CFFFFF":(0x20A00000,0x20CFFFFF),
 "D) 0xD0000000..0xDFFFFFFF":(0xD0000000,0xDFFFFFFF),
 "E) 0xF0000000..0xFFFFFFFF":(0xF0000000,0xFFFFFFFF),
 "F) 0xFF000000..0xFFFFFFFF":(0xFF000000,0xFFFFFFFF),
 "G) 0x30010000..0x30010FFF":(0x30010000,0x30010FFF),
 "H) 0x30010400..0x300104FF":(0x30010400,0x300104FF),
}
def report(name,lo,hi,limit=80):
    ts=sorted([v for v in valmap if lo<=v<=hi])
    vm=sorted([v for v in mv if lo<=v<=hi])
    print("\n===== %s : LDR物化常量 %d 个, movw/movt %d 个 =====" % (name,len(ts),len(vm)))
    for v in ts:
        ss=valmap[v]
        print("   0x%08X  x%-3d 站: %s" % (v,len(ss),
              " ".join("%s@0x%08X"%(k,s) for (s,m,k) in sorted(ss)[:6]) + (" ..." if len(ss)>6 else "")))
    for v in vm:
        print("   [mv] 0x%08X x%d 站 %s" % (v,len(mv[v])," ".join("0x%08X"%s[0] for s in mv[v][:5])))
for name,(lo,hi) in RANGES.items():
    report(name,lo,hi)

print("\n===== 0x30010000 全镜像所有 4 字节字 ===")
for i in np.nonzero(words==np.uint32(0x30010000))[0]:
    print("   word@0x%08X" % (BASE+int(i)*4))
print("===== 0x30010434 全镜像所有 4 字节字 =====")
for i in np.nonzero(words==np.uint32(0x30010434))[0]:
    print("   word@0x%08X" % (BASE+int(i)*4))

# ---- 3. BL / BLX 目标索引 ----
def bl_targets():
    out=collections.defaultdict(list)
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:      # BL
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            out[site+8+imm*4].append((site,"BL","ARM"))
        elif (w>>24)==0xFA:    # BLX imm
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            out[site+8+imm*4+(1<<1)].append((site,"BLX","ARM"))
    return out
bl=bl_targets()
INTERESTING = [0x0202C83C,0x0202C85C,0x0202C874,0x0202C88C,0x0202C8A8,0x0202C8C0,0x0202C8E0,0x0202C8F8,
               0x02028B44,0x02028964,0x02026A48,0x0202C818,0x0202C81C]
print("\n===== BL 目标索引（关键函数） =====")
for t in sorted(set(INTERESTING)):
    ss=bl.get(t,[])
    print("  0x%08X : %d 个调用点  %s" % (t,len(ss)," ".join("0x%08X"%s[0] for s in sorted(ss)[:14])))

# ---- 4. 这些函数是否作为数据字出现（vtable 槽） ----
print("\n===== 关键函数作为数据字出现的位置（vtable 槽候选） =====")
for t in sorted(set(INTERESTING)):
    occ=[BASE+int(i)*4 for i in np.nonzero(words==np.uint32(t))[0]]
    print("  0x%08X : %d 处  %s" % (t,len(occ)," ".join("0x%08X"%a for a in occ[:10])))

# ---- 5. vtable 0x020D3C38 ----
print("\n===== vtable 0x020D3C38 附近 40 字 =====")
for k in range(-8, 40):
    a=0x020D3C38+4*k
    print("   0x%08X: 0x%08X" % (a, rd32(a) or 0))
