
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
targets={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w>>28)==0xF: continue
    k=(w>>25)&7
    if k in (0b100,0b101):
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        targets.setdefault(t,[]).append(BASE+o)
cand=[t for t in targets if 0x02673300<=t<=0x026736E4]
print("该范围内被调用的入口: %s"%(", ".join("0x%08X"%t for t in sorted(cand))))
# 找能线性解码覆盖 0x026736E4 的最晚起点
best=None
for t in sorted(cand):
    ins=list(md.disasm(bytes(IMG[t-BASE:0x026736E8-BASE]),t))
    if 0x026736E4 in set(i.address for i in ins): best=t
print("覆盖 0x026736E4 的最晚调用入口 = 0x%08X"%(best or 0))
if best:
    print("它的调用者: %s"%(", ".join("0x%08X"%x for x in targets.get(best,[])[:8])))
