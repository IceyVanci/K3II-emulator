# -*- coding: utf-8 -*-
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def w32(a):
    o=a-BASE; return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def first(a):
    w=w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
def dump(s,n,label):
    print("--- %s  @%08X" % (label,s))
    for k in range(n):
        a=s+4*k; w=w32(a)
        t = ("-> %-24s exec=%d" % (first(w), 1 if ex(w) else 0)) if (w and BASE<=w<BASE+N) else ""
        print("   [%2d] %08X: %08X %s" % (k,a,w,t))
dump(0x02A58B2C,16,"pin-class vtable (ctor 0x02703A34 stores 0x02A58B3C)")
dump(0x02A77390,8,"second vtable 0x02A77394 (ctor 0x02703F70)")
dump(0x02A62280,8,"class of 0x023001A0 (singleton 0x4047929C)")
