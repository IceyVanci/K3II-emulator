
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import struct
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
TAB=0x02133958
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else None
print("分派表基址 = 0x%08X"%TAB)
for cl in (0x8035,0x8036,0x804D,0x804F,0x8058):
    a=TAB+cl*4; v=img32(a)
    print("   服务类 0x%04X → 表项@0x%08X = 0x%08X"%(cl,a,v or 0))
h=img32(TAB+0x804D*4)
if h and 0x02000000<=h<0x03000000:
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    print("")
    print("=== 服务类 0x804D 处理函数 0x%08X ==="%h)
    o=[]
    for i in md.disasm(bytes(IMG[h-BASE:h-BASE+0x80]),h):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(o)>=26: break
    print("\n".join(o))
