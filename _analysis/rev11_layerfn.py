
"""反汇编 0x024F3C20（使用层描述表字面量的函数），看它干什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
md.detail=True
start=0x024F3C20
o=[]
for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x400]),start):
    lit=""
    # 找 pc 相对字面量
    if "[pc," in i.op_str:
        try:
            disp=int(i.op_str.split("[pc,")[1].split("]")[0].strip(),16)
            va=i.address+8+(disp if disp<0x800 else disp-0x1000)
            v=int.from_bytes(IMG[va-BASE:va-BASE+4],"little")
            lit="   ; [0x%08X]=0x%08X"%(va,v)
        except Exception:
            pass
    o.append("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit))
print("\n".join(o[:90]))
