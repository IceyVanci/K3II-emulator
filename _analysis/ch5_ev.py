
"""事件对象 0x40A02588（槽 108 / id 109）：谁等它、谁发它。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
s=find(0x40A02588)
print("字面量 0x40A02588 出现 %d 处：%s"%(len(s),", ".join("0x%08X"%x for x in s)))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for lit in s:
    # 找引用该字面量的 ldr
    for a in range(max(BASE,lit-0x1000),min(BASE+N-4,lit+4),4):
        pass
    print("")
    print("=== 字面量 0x%08X 附近（前后 0x40 字节）==="%lit)
    start=lit-0x20
    o=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x50]),start):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    print("\n".join(o[:18]))
