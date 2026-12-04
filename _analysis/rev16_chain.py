
"""追 0x024B70D4 的调用者，以及它用的 getter 家族 0x024FA2C0..。"""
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
    # 向上找 push{...,lr}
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
    return out[:10]
for t in (0x024B70D4,):
    cs=callers(t)
    print("=== 0x%08X 的 BL 调用者: %d 处 ==="%(t,len(cs)))
    for c in cs:
        f=enclosing(c)
        print("   BL@0x%08X  所在函数=%s"%(c, ("0x%08X"%f) if f else "?"))
    print("   数据/指针引用: %s"%(ptr_refs(t) or "无"))
print("")
print("=== getter 家族 0x024FA2C0-0x024FA308 的指针引用（是否在 vtable 里）===")
for g in (0x024FA2C0,0x024FA2C8,0x024FA2D0,0x024FA2D8,0x024FA2E0,0x024FA2E8,0x024FA2F0,0x024FA2F8,0x024FA300,0x024FA308):
    pr=ptr_refs(g)
    print("  0x%08X -> %s"%(g, ", ".join("0x%08X"%x for x in pr) or "无"))
