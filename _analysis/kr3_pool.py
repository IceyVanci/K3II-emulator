
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else 0
def txt(a,n=32):
    o=a-BASE
    if not (0<=o<N): return ""
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n])
print("=== words 0x02518AE0..0x02518B40 ===")
for a in range(0x02518AE0,0x02518B44,4):
    v=u32(a); tag=""
    if 0x02000000<=v<0x03000000: tag=" -> image 0x%08X  '%s'"%(v,txt(v,24))
    elif 0x30000000<=v<0x50000000: tag=" -> mmio/ram"
    print("  0x%08X = 0x%08X%s"%(a,v,tag))
print("")
print("=== who calls these (BL/BLX-immediate scan) ===")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def callers(tgt):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w & 0xF0000000)!=0xEB000000: continue
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        if t==tgt: out.append(BASE+o)
    return out
for t,name in [(0x025186FC,"getc(收一字节)"),(0x02518734,"transfer? (this,arg)"),(0x02518778,"bitwriter 0/1/2"),
               (0x02518864,"chan reset"),(0x025188D0,"read reg @idx"),(0x02518934,"write reg @idx"),
               (0x025189A8,"probe/init dev"),(0x025184F8,"ctor"),(0x02518698,"chan close"),(0x02518680,"idle/abort")]:
    c=callers(t)
    print("  0x%08X %-24s 调用者 %d: %s"%(t,name,len(c),", ".join("0x%08X"%x for x in c[:12])))
