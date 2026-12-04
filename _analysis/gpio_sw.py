
# -*- coding: utf-8 -*-
"""gpio_sw.py - CMatrixSwitchService 的构造/选组/采样链反汇编（只读镜像）"""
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
            t=ins.op_str.split("#")[1]
            neg=t.startswith("-"); t=t.lstrip("-")
            try: imm=int(t.split("]")[0].strip(),0)
            except: imm=None
            if imm is not None:
                if neg: imm=-imm
                v=rd32(ins.address+8+imm)
                if v is not None: s+="  ; [0x%08X]=0x%08X" % (ins.address+8+imm,v)
        print(s)
if __name__=="__main__":
    j=sys.argv[1] if len(sys.argv)>1 else "all"
    if j in ("all","ctor"): dis(0x0209BEE0,0x0209BF90,"CMatrixSwitchService 构造 0x0209BEF0")
    if j in ("all","sel"):  dis(0x0209BE50,0x0209BFF0,"选组 0x0209BE68 + 采样 0x0209BFE8")
    if j in ("all","poll"): dis(0x0209BFF0,0x0209C0B4,"poll 0x0209C02C")
    if j in ("all","reg"):  dis(0x02074C20,0x02074C80,"注册表 0x02074C38"); dis(0x020B9590,0x020B95F0,"0x020B95A8"); dis(0x020B7B10,0x020B7B60,"0x020B7B2C")
