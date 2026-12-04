# -*- coding: utf-8 -*-
import sys, struct, collections, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
N=len(IMG)//4; words=struct.unpack("<%dI"%N, IMG[:N*4])
z=json.load(open("_analysis/s2_zone.json"))
c=collections.Counter(str(v) for v,a in z)
print("0x40A02000..0x40A03FFF 区间 23 个对齐常量的取值分布:")
for k,n in c.most_common(): print("   0x%s x%d"%(k,n))
tot=collections.Counter()
for w in words:
    if 0x40A02000<=w<0x40A04000: tot[w]+=1
print("\n全镜像内这些值的总出现次数:")
for k,n in tot.most_common(10): print("   0x%08X x%d"%(k,n))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("\n抽查命中点上下文 (0x02BC5270 附近, 该处 0x40A03268):")
for ins in md.disasm(IMG[0x02BC5260-BASE:0x02BC5288-BASE],0x02BC5260):
    print("   0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n0x40A03234 是否在被 decode 成「有效 ARM 指令」的流里？看一处 0x02BE7E3C:")
for ins in md.disasm(IMG[0x02BE7E20-BASE:0x02BE7E50-BASE],0x02BE7E20):
    print("   0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
