
"""看 0x02049CEC：谁把 CAfFactory 的 vtable 装进对象。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def func_start(a):
    for d in range(4,0x1000,4):
        w=u32(a-d)
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): return a-d
    return a & ~3
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
s=func_start(0x02049CEC)
print("0x02049CEC 所在函数起点: 0x%08X"%(s))
k=0
for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0x100]),s):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    mark="  <<<" if i.address==0x02049CEC else ""
    print("0x%08X  %-8s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); k+=1
    if k>=24: break
print("")
def callers(t):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: out.append(a)
    return out
cs=callers(s)
print("该函数 0x%08X 的 BL 调用者: %d 个 %s"%(s,len(cs),[("0x%08X"%c) for c in cs[:8]]))
