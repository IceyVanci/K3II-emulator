
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
out=[]
for i in md.disasm(bytes(IMG[0x026737A8-BASE:0x026737A8-BASE+0x110]),0x026737A8):
    s="   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str)
    if i.mnemonic=="bl" or i.mnemonic=="blx": s+="   <-- 调用"
    out.append(s)
    if len(out)>=42: break
print("=== LVS 构造之后的 LV 初始化序列 0x026737A8 起 ===")
print("\n".join(out))
