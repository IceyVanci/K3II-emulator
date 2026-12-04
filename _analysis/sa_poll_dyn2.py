# -*- coding: utf-8 -*-
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read()
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else None
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little")
def dis(s,e,label=""):
    print("="*72); print("### %08X..%08X %s" % (s,e,label)); print("="*72)
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    for ins in md.disasm(img[s-BASE:e-BASE], s):
        raw=w32(ins.address); tag=""
        k=raw & 0x0F000000
        if k in (0x0B000000,0x0A000000):
            d=raw & 0xFFFFFF
            if d & 0x800000: d-=0x1000000
            tag="  ; -> %08X" % ((ins.address+8+d*4)&0xFFFFFFFF)
        print("%08X: %08X  %-7s %-30s exec=%d%s" % (ins.address,raw,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
dis(0x026FEAE0, 0x026FEB40, "caller lr=026FEB18")
dis(0x02300190, 0x023001F0, "caller lr=023001C0..")
