
"""验证镜像的段布局：file 0x0 / 0xF000 / 0x26D8 各是什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for off,label in ((0x0,"file 0x0000（当前映射到 0x02000000）"),
                  (0x200,"file 0x0200"),
                  (0xF000,"file 0xF000"),
                  (0x26D8,"file 0x26D8（若 0x01000000 段在文件头则是这里）"),
                  (0x1000000,"file 0x1000000（版权块）")):
    bs=IMG[off:off+32]
    print("=== %s ==="%label)
    print("   字节: %s"%bs.hex(" "))
    n=0
    for i in md.disasm(bs,0x01000000+off):
        print("     0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
        if n>=6: break
    if n==0: print("      (ARM 不可解码)")
    print("")
print("=== 全文件 BL 目标统计（看有多少指向镜像外）===")
import collections
N=len(IMG); BASE=0x02000000
tgt=collections.Counter()
outside=[]
for a in range(BASE,BASE+N-4,4):
    w=int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
    if (w>>24)&0x0F==0x0B:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        if not (BASE<=t<BASE+N):
            outside.append((a,t))
cnt=collections.Counter()
for a,t in outside:
    cnt[(t>>16)<<16]+=1
print("  指向镜像外的 BL 共 %d 条"%len(outside))
for k,v in cnt.most_common(8):
    print("     目标段 0x%08X: %d 条"%(k,v))
