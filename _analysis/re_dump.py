
import sys
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def dump(a0,a1):
    for ins in md.disasm(IMG[a0-BASE:a1-BASE],a0):
        print("  %08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
import sys
a0=int(sys.argv[1],16); a1=int(sys.argv[2],16)
dump(a0,a1)
