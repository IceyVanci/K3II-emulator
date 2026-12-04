# -*- coding: utf-8 -*-
"""Find 'ldr rX,[rY]; ldr rX,[rX,#8]; blx rX' virtual-dispatch sites, and count slot-2 calls."""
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

blx=[(BASE+i*4, w) for i,w in enumerate(words) if (w & 0x0FFFFFF0)==0x012FFF30]
print("blx reg sites:", len(blx))
hits=[]
for a,w in blx:
    rn=(w>>0)&0xF
    # look back up to 5 instrs for ldr rn,[rn,#8]
    hist=[]
    for k in range(1,6):
        p=a-4*k
        if p<BASE: break
        pw=w32(p)
        if pw is None: break
        hist.append((p,pw))
    slot=None
    for p,pw in hist:
        if (pw & 0x0FF00FFF)==0x05900008 and ((pw>>16)&0xF)==rn and ((pw>>12)&0xF)==rn:
            slot=p; break
    if slot is not None:
        hits.append((a,rn,slot))
print("slot-2 (&8) virtual dispatch sites:", len(hits))
from collections import Counter
print("executed:", sum(1 for a,r,s in hits if ex(a)))
for a,r,s in hits[:40]:
    print("   blx r%-2d at %08X (load at %08X) exec=%d" % (r,a,s,1 if ex(a) else 0))
# also slot at other offsets for context
off=Counter()
for a,w in blx:
    rn=w & 0xF
    for k in range(1,6):
        p=a-4*k; pw=w32(p)
        if pw is None: break
        if (pw & 0x0FF00F00)==0x05900000 and ((pw>>16)&0xF)==rn and ((pw>>12)&0xF)==rn:
            off[pw & 0xFFF]+=1; break
print()
print("virtual-call slot offsets (imm12) histogram:", off.most_common(8))
