# -*- coding: utf-8 -*-
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
BIT=open("_analysis/p5_bitmap.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
words=struct.unpack_from("<%dI"%(N//4),img,0)
blx=[(BASE+i*4,w) for i,w in enumerate(words) if (w & 0x0FFFFFF0)==0x012FFF30]
exec_hits=[]
for a,w in blx:
    rn=w&0xF
    for k in range(1,6):
        p=a-4*k; pw=w32(p)
        if pw is None: break
        if (pw & 0x0FF00FFF)==0x05900008 and ((pw>>16)&0xF)==rn and ((pw>>12)&0xF)==rn:
            if ex(a): exec_hits.append((a,rn,p))
            break
print("executed slot-2 dispatch sites:", len(exec_hits))
for a,r,p in exec_hits:
    print()
    print("  === blx r%d @ %08X (vtable load @ %08X)" % (r,a,p))
    s=a-0x20
    for ins in md.disasm(img[s-BASE:a-BASE+4], s):
        raw=w32(ins.address); tag=""
        if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
            d=raw & 0xFFFFFF
            if d & 0x800000: d-=0x1000000
            tag="  ; -> %08X" % ((ins.address+8+d*4)&0xFFFFFFFF)
        print("     %08X: %-7s %-28s exec=%d%s" % (ins.address,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
