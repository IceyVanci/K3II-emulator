
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 在 0x02674000-0x026743B4 找 prologue
found=[]
for a in range(0x02674000,0x026743B4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if ((w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)) or ((w & 0xFFFFF000)==0xE24DD000):
        found.append(a)
print("0x02674000-0x026743B4 里的 prologue 候选: %s"%((", ".join("0x%08X"%x for x in found)) or "无"))
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
targets={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w>>28)==0xF: continue
    k=(w>>25)&7
    if k in (0b100,0b101):
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        targets.setdefault(t,[]).append(BASE+o)
for t in found:
    print("   prologue 0x%08X 的调用者: %s"%(t,", ".join("0x%08X"%x for x in targets.get(t,[])[:6]) or "（无）"))
print("")
print("=== 0x026742C0..0x02674340 反汇编（找函数边界）===")
o=[]
for i in md.disasm(bytes(IMG[0x026742C0-BASE:0x02674340-BASE]),0x026742C0):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o))
