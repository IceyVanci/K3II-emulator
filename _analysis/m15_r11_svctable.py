
# -*- coding: utf-8 -*-
"""m15_r11_svctable —— 服务号 0x8xxxxxxx 那一族在镜像里怎么被引用：找派发表/比较点。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def word(a): return struct.unpack_from("<I", IMG, a-BASE)[0]

SVC=[0x80700100,0x80340200,0x80360500,0x80580100]
print("=== 已知服务号的字面量位置 ===")
for s in SVC:
    hits=[a for a in range(0x02000000,0x02000000+N-4,4) if word(a)==s]
    print("  0x%08X : %d 处  %s" % (s, len(hits), " ".join("0x%08X"%h for h in hits[:6])))

print()
print("=== 镜像里所有 0x80xxxxxx 形态的常量（前 40 个不同值）===")
vals=collections.Counter()
for a in range(0x02000000,0x02000000+N-4,4):
    w=word(a)
    if (w & 0xFF000000)==0x80000000 and (w & 0x0000FF00)==0:
        vals[w]+=1
for v,c in vals.most_common(40):
    print("  0x%08X  ×%d" % (v,c))

print()
print("=== 服务号被谁比较/装载（找 ldr rX,[pc,#..] 指向这些字面量）===")
lit_addrs=[]
for s in SVC:
    lit_addrs += [a for a in range(0x02000000,0x02000000+N-4,4) if word(a)==s]
for la in lit_addrs:
    refs=[]
    for a in range(0x02000000, 0x02000000+N-4, 4):
        w=word(a)
        if (w & 0xFFF00000)==0xE59F0000:      # ldr rX,[pc,#imm]
            imm=w & 0xFFF
            if a+8+imm==la: refs.append(a)
    print("  字面量 0x%08X 被 %d 条 ldr 引用：%s" % (la, len(refs), " ".join("0x%08X"%r for r in refs[:6])))
