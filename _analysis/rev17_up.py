
"""继续向上追 0x0279554C。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def callers(target, limit=25):
    hits=[]
    for a in range(BASE, BASE+N-4, 4):
        w=u32(a)
        if (w>>24)&0x0F == 0x0B:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm -= 0x1000000
            if a+8+(imm<<2)==target: hits.append(a)
    return hits[:limit]
def enclosing(a):
    for d in range(4, 0x800, 4):
        w=u32(a-d)
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000):
            return a-d
    return None
def ptr_refs(target):
    pat=struct.pack("<I",target); out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out[:8]
cur=0x0279554C
seen=set()
for depth in range(6):
    if cur in seen: break
    seen.add(cur)
    print("=== 层级 %d: 函数 0x%08X ==="%(depth,cur))
    cs=callers(cur)
    pr=ptr_refs(cur)
    print("   BL 调用者 %d 处: %s"%(len(cs), ", ".join("0x%08X"%c for c in cs)))
    for c in cs:
        f=enclosing(c)
        print("      BL@0x%08X -> 函数 %s"%(c, ("0x%08X"%f) if f else "?"))
    print("   指针引用: %s"%(pr or "无"))
    if pr:
        print("      (可能在某张表/vtable 里)")
        break
    if cs:
        f=enclosing(cs[0])
        if f: cur=f
        else: break
    else:
        break
    print("")
