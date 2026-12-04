
import sys, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c=Cpu(IMG, mode="strict", with_devices=False)
for name,off in [("undef",4),("svc",8),("pabt",12),("dabt",16),("irq",24)]:
    try:
        t=c.exc.resolve_vector(off)
        print("vector %-6s off=0x%02X -> %s"%(name,off,t))
    except Exception as e:
        print("vector %-6s 解析失败: %s"%(name,e))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=90):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
t=c.exc.resolve_vector(8)
tgt=t[0] if isinstance(t,(tuple,list)) else t
print("=== SVC 入口桩 0x%08X ==="%(tgt or 0))
if tgt: print("\n".join(dis(tgt,0x80)))
