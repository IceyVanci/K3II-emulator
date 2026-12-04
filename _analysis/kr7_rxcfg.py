
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=40):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def dis(lo,hi,label):
    print("=== %s 0x%08X..0x%08X ==="%(label,lo,hi))
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        extra=""
        if i.mnemonic=="ldr" and i.op_str.startswith("r") and "[pc," in i.op_str:
            try:
                imm=int(i.op_str.split("#")[1].rstrip("]"),0)
                tgt=i.address+8+imm
                v=u32(tgt)
                extra="   ; [0x%08X]=0x%08X %s"%(tgt,v or 0, ("'"+txt(v,24)+"'") if v and 0x02000000<=v<0x03000000 else "")
            except Exception: pass
        print("  0x%08X  %-8s %-24s%s"%(i.address,i.mnemonic,i.op_str,extra))
    print("")
dis(0x0279ECD0,0x0279EE20,"0x30080010/14 构造点")
