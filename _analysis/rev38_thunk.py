
"""看通用入口桩 0x0270C1DC，确定 main 的正确取法。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x0270C1DC 起 12 条 ===")
n=0
for i in md.disasm(bytes(IMG[0x0270C1DC-BASE:0x0270C1DC-BASE+64]),0x0270C1DC):
    print("0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
    if n>=12: break
