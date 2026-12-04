
"""一直向上追到「没有调用者」的顶层，看系统初始化的入口在哪。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
CALLERS={}
for a in range(BASE,BASE+N-4,4):
    w=u32(a)
    if (w>>24)&0x0F==0x0B:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        CALLERS.setdefault(t,[]).append(a)
def func_start(a):
    for d in range(4,0x800,4):
        w=u32(a-d)
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): return a-d
    return a & ~3
level={0x02024308}; seen=set(level); tops=[]
for depth in range(1,11):
    nxt=set()
    for f in sorted(level):
        cs=CALLERS.get(f,[])
        if not cs:
            tops.append(f); continue
        for c in cs:
            s=func_start(c)
            if s not in seen:
                seen.add(s); nxt.add(s)
    print("L%-2d %d 个函数，累计已见 %d"%(depth,len(level),len(seen)))
    level=nxt
    if not level: break
print("")
print("没有调用者的顶层函数: %d 个"%len(tops))
for f in tops[:20]:
    print("   0x%08X"%f)
