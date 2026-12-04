
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x021365E0-BASE:0x02136680-BASE]),0x021365E0):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 就绪队列插入 0x021365E0..0x02136680 ===")
print("\n".join(o))
print("")
def callers(tgt):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & 0xFF000000)!=0xEB000000: continue
        off=w & 0xFFFFFF
        if off & 0x800000: off -= 0x1000000
        if a+8+off*4==tgt: out.append(a)
    return out
c=callers(0x021365E0)
print("调用 0x021365E0 的点：%d 个 %s"%(len(c),", ".join("0x%08X"%x for x in c[:10])))
