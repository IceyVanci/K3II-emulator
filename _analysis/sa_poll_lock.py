# -*- coding: utf-8 -*-
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read()
BIT=open("_analysis/p5_bitmap.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little")
def dis(s,e,label=""):
    print("="*74); print("### %08X..%08X %s"%(s,e,label)); print("="*74)
    for ins in md.disasm(img[s-BASE:e-BASE], s):
        raw=w32(ins.address); tag=""
        if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
            d=raw & 0xFFFFFF
            if d & 0x800000: d-=0x1000000
            tag="  ; -> %08X"%((ins.address+8+d*4)&0xFFFFFFFF)
        print("%08X: %08X  %-7s %-28s exec=%d%s"%(ins.address,raw,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
dis(0x02518498,0x02518500,"vfn2 that opens then tests")
dis(0x0252C060,0x0252C0C0,"lock/unlock wrappers")
