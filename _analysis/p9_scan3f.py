
import sys
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
strs=[]; ldrs=[]
for ins in md.disasm(IMG, BASE):
    if ins.mnemonic=="strb" and len(ins.operands)==2:
        m=ins.operands[1]
        if m.type==ARM_OP_MEM and m.mem.disp==0x3F:
            strs.append(ins.address)
    elif ins.mnemonic=="ldrb" and len(ins.operands)==2:
        m=ins.operands[1]
        if m.type==ARM_OP_MEM and m.mem.disp==0x3F:
            ldrs.append(ins.address)
print("全镜像里 strb ... [#0x3f] 共 %d 处:" % len(strs))
for a in strs: print("   strb @0x%08X" % a)
print()
print("全镜像里 ldrb ... [#0x3f] 共 %d 处:" % len(ldrs))
for a in ldrs: print("   ldrb @0x%08X" % a)
