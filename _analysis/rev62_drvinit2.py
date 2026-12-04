
"""找 0x024F503C 附近函数的起点与调用者（它往结构 +8 写 0x4041E878）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x024F5070-0x024F5090（看 0x024F503C 的字面量指向）===")
for a in range(0x024F5070,0x024F5090,4):
    print("   0x%08X: 0x%08X"%(a,u32(a)))
print("")
# 找函数起点
start=None
for d in range(4,0x1000,4):
    w=u32(0x024F503C-d)
    if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000):
        start=0x024F503C-d; break
print("0x024F503C 所在函数起点: %s"%(("0x%08X"%start) if start else "?"))
if start:
    print("=== 反汇编 ===")
    n=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x140]),start):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
        if n>=45: break
    print("")
    def callers(t):
        hits=[]
        for a in range(BASE,BASE+N-4,4):
            w=u32(a)
            if (w>>24)&0x0F==0x0B:
                imm=w&0xFFFFFF
                if imm&0x800000: imm-=0x1000000
                if a+8+(imm<<2)==t: hits.append(a)
        return hits
    cs=callers(start)
    print("BL 调用者: %s"%( ", ".join("0x%08X"%c for c in cs[:10]) or "无"))
    import struct
    pr=[]; k=0; pat=struct.pack("<I",start)
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        pr.append(BASE+j); k=j+1
    print("指针引用: %s"%( ", ".join("0x%08X"%x for x in pr[:10]) or "无"))
