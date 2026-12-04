# -*- coding: utf-8 -*-
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read()
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little")
def dis(s,e,label=""):
    print("="*70); print("### %08X..%08X %s" % (s,e,label)); print("="*70)
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    for ins in md.disasm(img[s-BASE:e-BASE], s):
        raw=w32(ins.address); tag=""
        if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
            d=raw & 0xFFFFFF
            if d & 0x800000: d-=0x1000000
            tag="  ; -> %08X" % ((ins.address+8+d*4)&0xFFFFFFFF)
        print("%08X: %08X  %-7s %s%s" % (ins.address,raw,ins.mnemonic,ins.op_str,tag))
dis(0x02907840, 0x029078E8, "movw triple A")
dis(0x029C1F20, 0x029C2190, "movw triple B")
