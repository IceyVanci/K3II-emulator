# -*- coding: utf-8 -*-
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def w32(a):
    o=a-BASE
    return int.from_bytes(img[o:o+4],"little") if 0<=o<=N-4 else None
def first(a):
    w=w32(a)
    if w is None: return "?"
    for ins in md.disasm(struct.pack("<I",w),a): return "%s %s"%(ins.mnemonic,ins.op_str)
    return "?"
def dump(start, n, label=""):
    print("--- vtable-ish @%08X  %s" % (start,label))
    for k in range(-2, n):
        a=start+4*k
        w=w32(a)
        mark=""
        if w is not None and BASE<=w<BASE+N: mark="  -> %s" % first(w)
        print("    [%2d] %08X: %08X%s" % (k,a,w,mark))
for st,n,lab in [(0x02A62280,6,"class of 0x023001A0"),
                 (0x02A63B14,12,"class of 0x02308FC4"),
                 (0x02A5828C,5,"class of 0x02518498"),
                 (0x02A5BDC4,11,"class of 0x02524A90"),
                 (0x02A62B20,6,"class of 0x02594978")]:
    dump(st,n,lab)
