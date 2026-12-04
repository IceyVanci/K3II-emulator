
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 镜像前 0x60 字节（向量表）===")
for a in range(0,0x60,4):
    v=struct.unpack_from("<I",IMG,a)[0]
    print("   [0x%02X] = 0x%08X"%(a,v))
print("")
print("=== 0x170..0x1D0 反汇编（对应出错时的 PC）===")
o=[]
for i in md.disasm(bytes(IMG[0x160:0x1D8]),0x02000160):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o))
