
"""谁写层描述表 0x404A7900？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v in (0x404A7900,0x404A7A10,0x404A7920,0x404A7940):
    s=find(v)
    print("0x%08X 作为字面量 %d 处: %s"%(v,len(s),", ".join("0x%08X"%x for x in s[:8])))
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
lits=find(0x404A7900)
for lit in lits[:4]:
    # 找引用它的 ldr
    for a in range(max(BASE,lit-0x1000),min(BASE+N-4,lit+8),4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & 0x0F7F0000)!=0x051F0000: continue
        if ((w>>12)&0xF)==0xF: continue
        dirn=(w>>23)&1; off=(w & 0xFFF)
        t = a+8+off if dirn else a+8-off
        if t==lit:
            print("")
            print("=== 引用 0x%08X 的 ldr @0x%08X 附近 ==="%(lit,a))
            o=[]
            for i in md.disasm(bytes(IMG[a-0x30-BASE:a+0x30-BASE]),a-0x30):
                o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
            print("\n".join(o[:22]))
            break
