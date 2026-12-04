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
print("== small wrappers around 0x02518480 ==")
for ins in md.disasm(img[0x02518480-BASE:0x02518498-BASE], 0x02518480):
    raw=w32(ins.address); tag=""
    if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
        d=raw & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        tag="  ; -> %08X"%((ins.address+8+d*4)&0xFFFFFFFF)
    print("%08X: %08X  %-7s %-24s exec=%d%s"%(ins.address,raw,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
print()
print("== literal-pointer refs of the four 'callback' addresses ==")
for t in (0x02703BB0,0x02703C78,0x02703C98,0x02703D14,0x02703BA4,0x02703C6C,0x02703D08,0x02703A34):
    b=struct.pack("<I",t); hits=[]; k=img.find(b)
    while k>=0: hits.append((BASE+k,"align" if k%4==0 else "unalign")); k=img.find(b,k+1)
    print("  %08X refs=%d %s"%(t,len(hits),hits[:6]))
print()
print("== executed call sites of 0x02704038 / 0x02704044 (from static scan) ==")
import json
idx=json.load(open("_analysis/sa_poll_index.json"))
for t in (0x02704038,0x02704044):
    hits=[(s,k,c) for s,tt,k,c in idx["branches"] if tt==t]
    exs=[s for s,k,c in hits if ex(s)]
    print("  %08X: %d sites, executed: %s"%(t,len(hits),["%08X"%s for s in exs]))
