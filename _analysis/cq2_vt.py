
"""0x02518700 有没有作为函数指针出现在数据里（虚表/回调表）？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v,name in [(0x02518700,"通道接收"),(0x026CA97C,"数据就绪位"),(0x026CA4FC,"取数据字节")]:
    s=find(v)
    print("%s 0x%08X 作为字面量出现 %d 处: %s"%(name,v,len(s),", ".join("0x%08X"%x for x in s[:6])))
print("")
print("=== 周边函数（0x025186C0 起）看这一族的用途 ===")
sys.path.insert(0,".")
import struct as st
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x025186C0-BASE:0x02518700-BASE]),0x025186C0):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o))
