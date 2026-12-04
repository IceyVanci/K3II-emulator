
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x027B2D90 起 40 条 ===")
n=0
for i in md.disasm(bytes(IMG[0x027B2D90-BASE:0x027B2D90-BASE+0x120]),0x027B2D90):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=40: break
print("")
print("=== 0x027B2D90 的调用者 ===")
def callers(t):
    hits=[]
    for a in range(BASE,BASE+len(IMG)-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: hits.append(a)
    return hits
print("  ", ", ".join("0x%08X"%c for c in callers(0x027B2D90)[:10]) or "无")
print("  函数起点候选 0x027B2D80-0x027B2D90:")
for a in range(0x027B2D60,0x027B2D94,4):
    print("    0x%08X: 0x%08X"%(a,u32(a)))
