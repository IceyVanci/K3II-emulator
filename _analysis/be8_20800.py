
import json, struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
d=json.load(open('k3ii/board/k3ii.json',encoding='utf-8'))
print("sram:",[(x.get('name'),x.get('base'),x.get('size')) for x in d['sram']])
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=60):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x024F4140..0x024F41B0（往 0x20800100 写脉冲的那段）===")
print("\n".join(dis(0x024F4140,0x80)))
