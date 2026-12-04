
"""启动代码 0x02009340-0x02009800 为什么引用 0x02020000 / 0x02020100 / 0x02020200？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02020000 起的 16 个字（看是不是向量表/跳转表）===")
for i in range(16):
    print("   0x%08X: 0x%08X"%(0x02020000+i*4, u32(0x02020000+i*4)))
print("")
print("=== 0x02009340 起 26 条 ===")
n=0
for i in md.disasm(bytes(IMG[0x02009340-BASE:0x02009340-BASE+0x90]),0x02009340):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=26: break
