
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=56):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
print("=== 引用虚表 0x02A5828C / 0x02A582A8 的数据 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if w in (0x02A5828C,0x02A582A8):
        a=BASE+o
        print("  0x%08X 引用 0x%08X"%(a,w))
        for k in range(-0x20,0x24,4):
            v=u32(a+k); extra=""
            if v and 0x02000000<=v<0x03000000:
                s=txt(v,32)
                if sum(1 for c in s[:20] if 32<=ord(c)<127)>=8: extra="  '%s'"%s
            print("       %+4d 0x%08X = 0x%08X%s"%(k,a+k,v or 0,extra))
print("")
print("=== BL 调用 0x025184F8(ctor) 的位置 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F000000)==0x0B000000 and (w & 0xF0000000)!=0xF0000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        if t==0x025184F8:
            print("   0x%08X"%(BASE+o))
