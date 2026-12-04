
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
out=[]
for i in md.disasm(bytes(IMG[0x024F4E94-BASE:0x024F4E94-BASE+0x80]),0x024F4E94):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=30: break
print("=== 子调用 0x024F4E94（id, r1, r2）===")
print("\n".join(out))
