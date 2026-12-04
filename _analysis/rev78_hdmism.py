
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02557F50 起 40 条（调用点在 0x02557F7C）===")
n=0
for i in md.disasm(bytes(IMG[0x02557F50-BASE:0x02557F50-BASE+0x100]),0x02557F50):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    mark=" <<< 调用点" if i.address==0x02557F7C else ""
    print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
    if n>=40: break
print("")
print("=== 函数起点 ===")
for d in range(4,0xC00,4):
    w=u32(0x02557F7C-d)
    if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000):
        print("   起点 0x%08X"%0x02557F7C-d); break
