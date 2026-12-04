
# -*- coding: utf-8 -*-
"""gpio_build.py - 两个描述符构建函数全貌（含 r4 来源）。只读镜像。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None
def dis(a,b,label):
    print("\n########## %s  0x%08X..0x%08X ##########" % (label,a,b))
    for ins in md.disasm(data[max(0,a-BASE):min(N,b-BASE)], a):
        ann=""
        if ins.mnemonic.startswith("ldr") and "pc" in ins.op_str:
            s=ins.op_str
            if "#" in s:
                t=s.split("#")[1]; neg=t.startswith("-"); t=t.lstrip("-")
                try: imm=int(t.split("]")[0].strip(),0)
                except: imm=None
                if imm is not None:
                    if neg: imm=-imm
                    tgt=ins.address+8+imm; v=rd32(tgt)
                    if v is not None:
                        ann="   ; [0x%08X]=0x%08X" % (tgt,v)
        print("  0x%08X  %-6s %-22s%s" % (ins.address,ins.mnemonic,ins.op_str,ann))
import sys
if __name__=="__main__":
    j=sys.argv[1]
    if j=="A": dis(0x020287F0,0x020289E4,"构建点A 前半 (找 r4/r5 来源)")
    elif j=="B": dis(0x022FE670,0x022FE748,"构建点B(0x022FE7E8 表的用户)")
