
import sys, struct
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
strs=[]; ldrs=[]; both=[]
for off in range(0,len(IMG)-4,4):
    w=IMG[off:off+4]
    a=BASE+off
    ins=list(md.disasm(w, a))
    if not ins: continue
    i=ins[0]
    if len(i.operands)!=2: continue
    m=i.operands[1]
    if m.type!=ARM_OP_MEM or m.mem.disp!=0x3F: continue
    if i.mnemonic=="strb": strs.append(a)
    elif i.mnemonic=="ldrb": ldrs.append(a)
print("strb [., #0x3f] 共 %d 处:" % len(strs))
for a in strs: print("   0x%08X" % a)
print()
print("ldrb [., #0x3f] 共 %d 处:" % len(ldrs))
for a in ldrs: print("   0x%08X" % a)
