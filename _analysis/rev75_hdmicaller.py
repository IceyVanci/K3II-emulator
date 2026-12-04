
"""找 0x02545EC8（读 hdmi +0x09 bit1）的调用者，看结果怎么被用。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def callers(t):
    hits=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: hits.append(a)
    return hits
def ptrs(t):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    return out
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for t in (0x02545EC8,0x02545ED0):
    cs=callers(t); ps=ptrs(t)
    print("0x%08X  BL调用者 %d: %s"%(t,len(cs),", ".join("0x%08X"%c for c in cs[:8]) or "无"))
    print("         指针引用 %d: %s"%(len(ps),", ".join("0x%08X"%c for c in ps[:8]) or "无"))
print("")
cs=callers(0x02545EC8)
if cs:
    a=cs[0]
    print("=== 调用点 0x%08X 附近 24 条 ==="%a)
    start=a-0x30
    n=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0xC0]),start):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        mark=" <<<" if i.address==a else ""
        print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
        if n>=24: break
