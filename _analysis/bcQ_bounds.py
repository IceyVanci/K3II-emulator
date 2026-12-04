
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
lo,hi=0x02672C00,0x02673A00
print("边界扫描 0x%08X..0x%08X（单指令解码，不连续扫）"%(lo,hi))
for a in range(lo,hi,4):
    w=img32(a)
    if w is None: continue
    ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+4]),a))
    if not ins: continue
    i=ins[0]
    if (i.mnemonic=="push" and "lr" in i.op_str) or (i.mnemonic=="pop" and "pc" in i.op_str) or (i.mnemonic=="bx" and "lr" in i.op_str):
        print("   0x%08X  %-6s %s"%(a,i.mnemonic,i.op_str))
