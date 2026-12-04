
import struct
from capstone import *
from capstone.arm import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def find_pcload(lo,hi,target):
    code=bytes(IMG[lo-BASE:hi-BASE])
    out=[]
    for i in md.disasm(code,lo):
        if i.mnemonic=="ldr" and len(i.operands)>=2:
            m=i.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                t=i.address+8+m.mem.disp
                if t==target:
                    out.append((i.address,i.mnemonic,i.op_str))
    return out
s=find_pcload(0x022EC000,0x022ED660,0x02A59754)
print("ldr pc-relative -> 0x022ED654:")
for a,m,o in find_pcload(0x022EC000,0x022ED660,0x022ED654): print("   0x%08X %s %s"%(a,m,o))
print("")
print("=== disasm 0x022ECF80..0x022ED0C0 (candidate ctor) ===")
code=bytes(IMG[0x022ECF80-BASE:0x022ED0C0-BASE])
for i in md.disasm(code,0x022ECF80):
    print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
