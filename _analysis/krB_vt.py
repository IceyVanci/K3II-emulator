
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=44):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
print("=== 虚表 0x02A5828C 附近 ===")
for a in range(0x02A58260,0x02A582F8,4):
    v=u32(a)
    tag=""
    if v and 0x02000000<=v<0x03000000:
        tag=" -> 代码 0x%08X"%v
        s=txt(v,20)
        if sum(1 for c in s if 32<=ord(c)<127)>=10: tag+="  '%s'"%s
    print("  0x%08X = 0x%08X%s"%(a,v or 0,tag))
print("")
def dis(lo,hi,label):
    print("=== %s ==="%label)
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        print("  0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    print("")
dis(0x02524C80,0x02524D40,"0x02524CFC 附近(实测 set_bits 的调用者)")
dis(0x02518B80,0x02518BEC,"写寄存器包装 0x02518B84")
