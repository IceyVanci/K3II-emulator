
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# find all prologues in 0x02660000..0x02674160, pick the LAST one whose linear flow contains 0x02674160
best=None
for a in range(0x02660000,0x02674160,4):
    w=img32(a)
    if w is None: continue
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
        ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+0x1600]),a))
        s=set(i.address for i in ins)
        if 0x02674160 in s: best=a
print("huge fn start = 0x%08X"%(best or 0))
if best:
    print("=== head ===")
    for i in md.disasm(bytes(IMG[best-BASE:best-BASE+0x50]),best):
        print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
