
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
cand=[t for t in targets if 0x02672000<=t<0x02673800]
print("被调用的目标地址落在 0x02672000-0x02673800 的：")
for t in sorted(cand):
    print("   0x%08X  ← 调用点 %s"%(t,", ".join("0x%08X"%x for x in targets[t][:5])))
