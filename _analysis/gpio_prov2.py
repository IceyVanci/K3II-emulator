
# -*- coding: utf-8 -*-
"""gpio_prov2.py - 两个非立即数注册点 (0x0202F6D0 / 0x0202FC2C) 的 id 来源"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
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
if __name__=="__main__":
    dis(0x0202F5D8,0x0202F6E0,"0x0202F5D8 (注册点 0x0202F6D0)")
    dis(0x0202FB90,0x0202FC50,"0x0202FB90 (注册点 0x0202FC2C)")
