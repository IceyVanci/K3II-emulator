
"""向上追调用者：0x024F3C20 <- 0x024B72B4 <- ?  （含 BL 与间接引用）"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def callers(target, limit=30):
    hits=[]
    for a in range(BASE, BASE+N-4, 4):
        w=u32(a)
        if (w>>24)&0x0F == 0x0B:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm -= 0x1000000
            if a+8+(imm<<2)==target: hits.append(a)
    return hits[:limit]
def ptr_refs(target):
    """数据里有没有直接存放这个地址的 4 字节"""
    pat=struct.pack("<I",target); out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out[:20]
for t,label in [(0x024B72B4,"0x024B72B4"),(0x024F3C20,"0x024F3C20")]:
    cs=callers(t)
    ps=ptr_refs(t)
    print("=== %s ==="%label)
    print("  BL 调用者(%d): %s"%(len(cs), ", ".join("0x%08X"%c for c in cs) or "无"))
    print("  数据/指针引用(%d): %s"%(len(ps), ", ".join("0x%08X"%c for c in ps) or "无"))
    print("")
