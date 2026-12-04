# -*- coding: utf-8 -*-
import json, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
idx=json.load(open("_analysis/sa_poll_index.json"))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
BR={}
for s,t,k,c in idx["branches"]: BR.setdefault(t,[]).append((s,k,c))
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
print("sites to 0x02704028:", len(BR.get(0x02704028,[])))
sites=BR.get(0x023001A0,[])
print("sites to 0x023001A0:", len(sites), ["%08X"%s for s,k,c in sites])
print()
print("== 0x02300048: 0x02703F70 call sites ==")
s=BR.get(0x02703F70,[])
print("count:", len(s), "first:", ["%08X"%x for x,k,c in s[:6]], "last:", ["%08X"%x for x,k,c in s[-3:]])
print()
print("== disassembly 0x023001A0 (first 0x50) ==")
for ins in md.disasm(img[0x023001A0-BASE:0x023001A0-BASE+0x50], 0x023001A0):
    raw=w32(ins.address); tag=""
    if (raw & 0x0F000000) in (0x0B000000,0x0A000000):
        d=raw & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        tag="  ; -> %08X"%((ins.address+8+d*4)&0xFFFFFFFF)
    print("%08X: %08X  %-7s %-26s exec=%d%s"%(ins.address,raw,ins.mnemonic,ins.op_str,1 if ex(ins.address) else 0,tag))
print()
print("== callers of 0x02594978 ==")
for s,k,c in BR.get(0x02594978,[]): print("   %08X %s cond=%X exec=%d"%(s,k,c,1 if ex(s) else 0))
