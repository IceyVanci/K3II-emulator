
# -*- coding: utf-8 -*-
"""gpio_blocks.py - 候选外设块寄存器使用图：按 0x400/0x40 块分组统计"被物化的绝对地址"

只读镜像。物化 = ARM pc 相对 LDR 读到的常量值（已排除 LDRB），这是最硬的静态证据：
一个地址只有出现在字面量池且被 LDR 读到，才说明代码真的把它当寄存器用。
"""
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
    if (w>>22)&1: continue
    imm=w & 0xFFF
    sites.append((site,(site+8+(imm if (w>>23)&1 else -imm)) & ~3))
for i in np.nonzero(half==np.uint16(0xF8DF))[0]:
    i=int(i)
    if i+1<len(half):
        site=BASE+i*2
        sites.append((site,((site+4)&~3)+(int(half[i+1])&0xFFF)))
val=collections.defaultdict(list)
for (s,slot) in sites:
    v=rd32(slot)
    if v is not None: val[v].append(s)
SELF_LO, SELF_HI = BASE, BASE+N

def blocks(lo,hi,grp,label,minn=2):
    sel={v:sorted(s) for v,s in val.items() if lo<=v<=hi and not (SELF_LO<=v<SELF_HI)}
    print("\n########## %s  0x%08X..0x%08X  (物化常量 %d 个) ##########" % (label,lo,hi,len(sel)))
    by=collections.defaultdict(list)
    for v,ss in sel.items(): by[v & ~(grp-1)].append((v,ss))
    for b in sorted(by):
        ents=sorted(by[b])
        if len(ents)<minn: continue
        tot=sum(len(ss) for _,ss in ents)
        print("  块 0x%08X : %d 个不同偏移, 共 %d 个物化站" % (b,len(ents),tot))
        for (v,ss) in ents:
            print("      +0x%03X  0x%08X  x%-3d  %s" % (v-b,v,len(ss)," ".join("0x%08X"%x for x in ss[:5])+(" ..." if len(ss)>5 else "")))
    rest=sorted(v for v in sel if len(by[v & ~(grp-1)])<minn)
    if rest:
        print("  (未成块的零散 %d 个: %s)" % (len(rest)," ".join("0x%08X"%v for v in rest[:24])))

import sys
if __name__=="__main__":
    j=sys.argv[1] if len(sys.argv)>1 else "all"
    if j in ("all","a"): blocks(0x30000000,0x3003FFFF,0x400,"0x30000000..0x3003FFFF 按 0x400 块")
    if j in ("all","b"): blocks(0xD0000000,0xD000FFFF,0x1000,"0xD0000000..0xD000FFFF 按 0x1000 页")
    if j in ("all","c"): blocks(0x30080000,0x30083FFF,0x1000,"0x30080000..0x30083FFF (USIO 对照)")
