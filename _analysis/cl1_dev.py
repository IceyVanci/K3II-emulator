
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x25B0268 一族读的字面量 ===")
for a in (0x025B0268,0x025B0278,0x025B0288):
    lit=a+8+0xD4
    print("   0x%08X ldr r0,[pc,#0xd4] → 字面量@0x%08X = 0x%08X"%(a,lit,img32(lit) or 0))
print("")
print("=== 0x025B0250..0x025B0290 完整 ===")
o=[]
for i in md.disasm(bytes(IMG[0x025B0250-BASE:0x025B02A0-BASE]),0x025B0250):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o))
print("")
print("=== 0x025B0330..0x025B0360 字面量池 ===")
for a in range(0x025B0330,0x025B0360,4):
    print("   0x%08X = 0x%08X"%(a,img32(a) or 0))
