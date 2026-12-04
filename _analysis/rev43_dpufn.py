
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x024F4044 起 70 条（pc=0x024F409C 在其中）===")
n=0
for i in md.disasm(bytes(IMG[0x024F4044-BASE:0x024F4044-BASE+0x160]),0x024F4044):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    mark="   <<< 写点" if i.address==0x024F409C else ""
    print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
    if n>=70: break
