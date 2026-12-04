
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
print("=== 向量表 0x02000000..0x02000020 ===")
for k in range(8):
    a=0x02000000+k*4
    print("   [%d] 0x%08X = 0x%08X"%(k,a,img32(a) or 0))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=80):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
svc=img32(0x02000008)
print("")
print("=== SVC 向量目标 0x%08X ==="%(svc or 0))
if svc and 0x02000000<=svc<0x03000000:
    print("\n".join(dis(svc,0x80)))
