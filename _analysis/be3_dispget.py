
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=40):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for lbl,a in [("显示对象来源 0x0281D25C",0x0281D25C),("0x02833F1C",0x02833F1C),("0x02833F24",0x02833F24),("0x027DCF54",0x027DCF54)]:
    print("=== %s ==="%lbl)
    print("\n".join(dis(a,0x60)))
    print("")
print("=== 0x02662C20 上文（谁调用这个装配函数）===")
print("\n".join(dis(0x02662BFC,0x40)))
