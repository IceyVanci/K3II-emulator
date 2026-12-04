
"""精确找 0x02714DB0 及周边函数的调用者。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def callers(target):
    hits=[]
    for a in range(BASE, BASE+N-4, 4):
        w=u32(a)
        if (w>>24)&0x0F == 0x0B:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm -= 0x1000000
            if a+8+(imm<<2)==target: hits.append(a)
    return hits
def enclosing(a):
    for d in range(4,0xC00,4):
        w=u32(a-d)
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000): return a-d
    return None
for t in (0x02714DB0,0x02714D8C,0x02714D00,0x02714C00,0x02715000):
    cs=callers(t)
    print("0x%08X BL调用者 %d: %s"%(t,len(cs), ", ".join("0x%08X(在%s)"%(c,("0x%08X"%enclosing(c)) if enclosing(c) else "?") for c in cs[:10])))
print("")
print("=== 0x02714DB0 完整反汇编（到 pop pc 为止）===")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
n=0
for i in md.disasm(bytes(IMG[0x02714DB0-BASE:0x02714DB0-BASE+0x300]),0x02714DB0):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit))
    n+=1
    if n>=45: break
