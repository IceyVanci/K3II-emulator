
"""全镜像找 0xFFE70000 的所有出现位置，并反查哪些指令会加载它们。"""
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
lits=find(0xFFE70000)
print("0xFFE70000 作为字面量出现 %d 处：%s"%(len(lits),", ".join("0x%08X"%x for x in lits)))
print("")
# 找哪些 PC 相对 ldr 指向这些字面量
print("加载这些字面量的 ldr 指令：")
for a in range(BASE,BASE+N-4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    dirn=(w>>23)&1; off=(w & 0xFFF)
    lit = a+8+off if dirn else a+8-off
    if lit in lits:
        print("   0x%08X  →  字面量 0x%08X （Rd=r%d）"%(a,lit,(w>>12)&0xF))
