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
print("### 0x02712D08 full (memset?)")
for ins in md.disasm(img[0x02712D08-BASE:0x02712D08-BASE+0x58], 0x02712D08):
    print("%08X: %08X  %-7s %-28s exec=%d"%(ins.address,w32(ins.address),ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0))
