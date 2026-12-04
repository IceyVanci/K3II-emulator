
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for start,n,label in ((0x0270BF4C,12,"0x0270BF4C 对象构造(装vtable)"),
                      (0x0270C034,18,"0x0270C034 创建"),
                      (0x0270BF7C,12,"0x0270BF7C")):
    print("=== %s ==="%label)
    k=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+n*4+16]),start):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); k+=1
        if k>=n: break
    print("")
