
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
starts=[]
for a in range(0x02670000,0x026737A4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000):
        ins=list(md.disasm(bytes(IMG[a-BASE:0x026737A8-BASE]),a))
        s=set(i.address for i in ins)
        if 0x026737A4 in s: starts.append(a)
print("覆盖 0x026737A4 的函数起点候选: %s"%(", ".join("0x%08X"%x for x in starts[-3:])))
fn=starts[-1] if starts else None
def callers(tgt):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w>>28)==0xF: continue
        k=(w>>25)&7
        if k in (0b100,0b101):
            t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
            if t==tgt: out.append(BASE+o)
    return out
if fn:
    c=callers(fn)
    print("函数 0x%08X 的直接调用者 %d 个: %s"%(fn,len(c),", ".join("0x%08X"%x for x in c[:10])))
    out=[]
    for i in md.disasm(bytes(IMG[fn-BASE:fn-BASE+0x60]),fn):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=20: break
    print("\n".join(out))
