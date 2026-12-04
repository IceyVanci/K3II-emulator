
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for g in [0x022ED8FC,0x022ED77C,0x022ED754,0x022ED66C]:
    code=bytes(IMG[g-BASE:g-BASE+0x60])
    ins=list(md.disasm(code,g))
    print("group 0x%08X -> %d ins"%(g,len(ins)))
    for i in ins[:12]:
        print("    0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    print("")
