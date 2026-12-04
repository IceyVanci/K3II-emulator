
import json,sys
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def dump(a0,a1):
    for ins in md.disasm(IMG[a0-BASE:a1-BASE], a0):
        print("  %08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
for rng in [(0x024E4D60,0x024E4E90),(0x024C53C0,0x024C5440),(0x024C5600,0x024C5680)]:
    print("=== %08X"%rng[0]); dump(*rng)
