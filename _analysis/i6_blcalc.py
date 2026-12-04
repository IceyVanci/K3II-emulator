
import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def decode(at):
    w=struct.unpack("<I", IMG[at-BASE:at-BASE+4])[0]
    ins=list(md.disasm(w.to_bytes(4,"little"), at))
    tgt=None
    if (w>>24)&0xF in (0xA,0xB):
        off=w & 0xFFFFFF
        if off & 0x800000: off-=0x1000000
        tgt=(at+8+off*4)&0xFFFFFFFF
    return w, (ins[0].mnemonic+" "+ins[0].op_str) if ins else "?", tgt
for at in (0x022E7C30, 0x022E7C44, 0x022E7C58, 0x022E7C6C):
    w,t,tgt = decode(at)
    print("%08X  word=%08X  %-22s 手算目标=%s" % (at,w,t,hex(tgt) if tgt else "-"))
print()
for at in (0x0213A4D8, 0x0213A4DC, 0x0213A4E0):
    w,t,tgt=decode(at)
    print("%08X  word=%08X  %s" % (at,w,t))
