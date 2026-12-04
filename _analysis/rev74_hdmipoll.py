
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02545E90 起 32 条（周期读 +0x009 的 pc=0x02545ED0 在其中）===")
n=0
for i in md.disasm(bytes(IMG[0x02545E90-BASE:0x02545E90-BASE+0x80]),0x02545E90):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    mark="  <<< 周期读点" if i.address==0x02545ED0 else ""
    print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
    if n>=32: break
print("")
print("=== 函数起点（向上找 push{...,lr}）===")
for d in range(4,0xC00,4):
    w=u32(0x02545ED0-d)
    if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000):
        print("   0x02545ED0 所在函数起点: 0x%08X"%0x02545ED0-d); break
print("")
print("=== 该函数的 BL 调用者 ===")
def callers(t,N=len(IMG)):
    hits=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: hits.append(a)
    return hits
for t in (0x02545E90,):
    print("   0x%08X: %s"%(t,", ".join("0x%08X"%c for c in callers(t)[:8]) or "无"))
