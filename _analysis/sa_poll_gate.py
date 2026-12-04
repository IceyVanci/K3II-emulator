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
        if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
            d=raw & 0xFFFFFF
            if d & 0x800000: d-=0x1000000
            tag="  ; -> %08X" % ((ins.address+8+d*4)&0xFFFFFFFF)
        # literal pool annotation for ldr rX,[pc,#imm]
        if (raw & 0x0F7F0000) == 0x051F0000 or (raw & 0x0F7F0000) == 0x059F0000:
            imm = raw & 0xFFF
            lit = ins.address + 8 + (imm if raw & 0x00800000 else -imm)
            tag += "   [lit %08X = %08X]" % (lit, w32(lit))
        print("%08X: %08X  %-7s %-30s exec=%d%s" % (ins.address,raw,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
dis(0x02308200, 0x023082A0, "gate thunks")
dis(0x02544CB0, 0x02544CC8, "svc gate")
dis(0x02712D08, 0x02712D30, "callee of 3F98 (memset?)")
