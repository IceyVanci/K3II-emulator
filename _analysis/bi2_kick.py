
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def dis(start,nb,maxn=60):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x024F405C 函数剩余部分 0x024F40D0..0x024F4150 ===")
print("\n".join(dis(0x024F40D0,0x80)))
print("")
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
# 函数起点可能早于 0x024F405C；先找它前面最近的 push
for a in (0x024F405C,):
    c=callers(a)
    print("直接调用 0x%08X 的地方: %d  %s"%(a,len(c),", ".join("0x%08X"%x for x in c[:8])))
print("")
print("=== 谁在写 0x20800500？找访问器函数 ===")
print("\n".join(dis(0x024F3B80,0x80)))
