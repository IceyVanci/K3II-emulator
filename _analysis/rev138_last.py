
"""0x02049CEC 到底在哪、在做什么？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
s=0x02049C90
n=0
for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0xB0]),s):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    mark="  <<< CAfFactory vtable" if i.address==0x02049CEC else ""
    print("0x%08X  %-8s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
    if n>=22: break
