
"""向上追 3 层：谁最终触发按键采样。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
CALLERS={}
def build():
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            t=a+8+(imm<<2)
            CALLERS.setdefault(t,[]).append(a)
build()
def func_start(a):
    for d in range(4,0x400,4):
        w=u32(a-d)
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): return a-d
    return a & ~3

md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
level={0x0209C02C}
seen=set()
for depth in range(4):
    nxt=set()
    print("=== 第 %d 层（%d 个）==="%(depth,len(level)))
    for f in sorted(level):
        cs=CALLERS.get(f,[])
        lbl="0x%08X"%f
        if depth>0:
            # 确认是函数起点
            if func_start(cs[0]) if cs else False:
                pass
        print("   0x%08X  被 %d 处调用: %s"%(f,len(cs),[("0x%08X"%c) for c in cs[:6]]))
        for c in cs:
            s=func_start(c)
            if s not in seen:
                seen.add(s); nxt.add(s)
    print("")
    level=nxt
    if not level: break
