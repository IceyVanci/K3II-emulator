
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=40):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for lbl,s in [("site 0x026671AC",0x02667160),("site 0x026627CC",0x026627A0)]:
    print("=== %s ==="%lbl)
    print("\n".join(dis(s,0x70)))
    print("")
