
"""确认 0x01000000 段缺失：统计指向它的调用，并看 0x02151A54 在做什么。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02151A30 起 20 条（未映射读发生在 0x02151A54）===")
n=0
for i in md.disasm(bytes(IMG[0x02151A30-BASE:0x02151A30-BASE+0x60]),0x02151A30):
    mark="  <<< 未映射读" if i.address==0x02151A54 else ""
    print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,mark)); n+=1
    if n>=20: break
print("")
print("=== 全镜像 BL/BLX 目标落在 0x01000000-0x01020000 的数量 ===")
cnt=collections.Counter()
tot=0
for a in range(BASE,BASE+N-4,4):
    w=u32(a)
    if (w>>24)&0x0F==0x0B:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        if 0x01000000<=t<0x01020000:
            tot+=1; cnt[(t>>12)<<12]+=1
print("  合计 %d 条"%tot)
for k,v in sorted(cnt.items()):
    print("   页 0x%08X: %d 条"%(k,v))
