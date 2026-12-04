
"""谁构造 CAfInstruction（vtable 0x020D3004 写在 0x0204AABC）？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def func_start(a):
    for d in range(4,0x1000,4):
        w=u32(a-d)
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): return a-d
    return a & ~3
# 构造器里存 vtable 的指令在 0x0204AABC，先找它所在函数
s=func_start(0x0204AABC)
print("0x0204AABC 所在函数起点: 0x%08X"%s)
def callers(t):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: out.append(a)
    return out
cs=callers(s)
print("构造器 0x%08X 的 BL 调用者: %d 个 %s"%(s,len(cs),[("0x%08X"%c) for c in cs[:8]]))
if cs:
    for c in cs[:3]:
        s2=func_start(c)
        c2=callers(s2)
        print("  0x%08X 所在函数 0x%08X 的调用者: %d 个 %s"%(c,s2,len(c2),[("0x%08X"%x) for x in c2[:5]]))
