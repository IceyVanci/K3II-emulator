
"""找 0x024B72B4 所在函数的起点（向上扫 push{...,lr}），并列出该函数的关键行为。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
BL=0x024B72B4
# ARM push {...,lr} = 0xE92D4xxx 其中 bit14 置位
def is_prologue(a):
    w=u32(a)
    if (w & 0xFFFF0000)==0xE92D0000:
        return bool(w & 0x4000)
    return False
cand=None
for d in range(4, 0x400, 4):
    if is_prologue(BL-d):
        cand=BL-d; break
print("0x024B72B4 所在函数起点候选: %s"%(("0x%08X"%cand) if cand else "未找到"))
if cand:
    print("")
    print("=== 函数头 0x%08X 起 40 条 ==="%cand)
    n=0
    for i in md.disasm(bytes(IMG[cand-BASE:cand-BASE+0x200]),cand):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit))
        n+=1
        if n>=40: break
