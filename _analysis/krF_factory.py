
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=48):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
print("=== 工厂函数 0x022F53C0..0x022F5500 ===")
for i in md.disasm(bytes(IMG[0x022F53C0-BASE:0x022F5500-BASE]),0x022F53C0):
    extra=""
    if "[pc," in i.op_str:
        try:
            imm=int(i.op_str.split("#")[1].rstrip("]"),0)
            t=i.address+8+imm; v=u32(t); s=txt(v or 0,32)
            extra="  ; [0x%08X]=0x%08X %s"%(t,v or 0,("'"+s+"'") if v and 0x02000000<=v<0x03000000 else "")
        except Exception: pass
    print("  0x%08X  %-8s %-26s%s"%(i.address,i.mnemonic,i.op_str,extra))
print("")
print("=== 谁在数据里引用工厂入口 0x022F5460/0x022F5468/0x022F5470 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if 0x022F53C0<=w<=0x022F54F0:
        a=BASE+o
        print("   0x%08X = 0x%08X"%(a,w))
