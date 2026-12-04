
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
needle=b"[LVS] Live View Allocating!"
i=0; hits=[]
while True:
    j=IMG.find(needle,i)
    if j<0: break
    hits.append(BASE+j); i=j+1
print("字符串出现位置: %s"%(", ".join("0x%08X"%h for h in hits)))
for h in hits:
    nd=struct.pack("<I",h); k=0
    idx=[]
    while True:
        m=IMG.find(nd,k)
        if m<0: break
        idx.append(BASE+m); k=m+1
    print("  被这些地方引用: %s"%(", ".join("0x%08X"%x for x in idx[:6])))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
if hits:
    for h in hits[:1]:
        nd=struct.pack("<I",h)
        m=IMG.find(nd)
        if m>=0:
            lit=BASE+m
            print("")
            print("=== 引用它的字面量 0x%08X 附近代码 ==="%lit)
            start=lit-0x60
            for ins in md.disasm(bytes(IMG[start-BASE:start-BASE+0x80]),start):
                print("   0x%08X  %-9s %s"%(ins.address,ins.mnemonic,ins.op_str))
