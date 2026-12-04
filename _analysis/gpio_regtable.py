
# -*- coding: utf-8 -*-
"""gpio_regtable.py - 资源注册表 API 与槽位提供者（只读镜像）"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4"); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None
def dis(a,b,label):
    print("\n##### %s 0x%08X..0x%08X #####" % (label,a,b))
    for ins in md.disasm(data[max(0,a-BASE):min(N,b-BASE)], a):
        s="  0x%08X  %-6s %-24s" % (ins.address,ins.mnemonic,ins.op_str)
        if ins.op_str and "[pc" in ins.op_str and "#" in ins.op_str:
            t=ins.op_str.split("#")[1]; neg=t.startswith("-"); t=t.lstrip("-")
            try: imm=int(t.split("]")[0].strip(),0)
            except: imm=None
            if imm is not None:
                if neg: imm=-imm
                v=rd32(ins.address+8+imm)
                if v is not None: s+="  ; [0x%08X]=0x%08X" % (ins.address+8+imm,v)
        print(s)
def callers(f):
    out=[]
    for i in range(len(words)):
        w=int(words[i]); site=BASE+i*4
        if (w>>24)==0xEB:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)
if __name__=="__main__":
    j=sys.argv[1] if len(sys.argv)>1 else "all"
    if j in ("all","api"):
        dis(0x02026BF0,0x02026D00,"注册表单例 0x02026C00 / 查找 0x02026CB0")
    if j in ("all","p11"):
        dis(0x027071C0,0x02707260,"P11 说法: 0x027071D8 / 0x02707220")
    if j in ("all","prov"):
        for f in (0x02026CB0,0x02026C7C,0x02026C80):
            cs=callers(f)
            print("\n== 0x%08X 的 BL 调用者 %d 个" % (f,len(cs)))
            print("   " + " ".join("0x%08X"%c for c in cs[:60]))
