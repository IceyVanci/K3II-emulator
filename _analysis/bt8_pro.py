
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 从 0x026736E4 向前找能线性解码到它的 prologue
best=None
for a in range(0x02673000,0x026736E4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000):
        ins=list(md.disasm(bytes(IMG[a-BASE:0x026736E8-BASE]),a))
        s=set(i.address for i in ins)
        if 0x026736E4 in s: best=a
print("包含 0x026736E4 的函数起点候选（最晚）= 0x%08X"%(best or 0))
if best:
    out=[]
    for i in md.disasm(bytes(IMG[best-BASE:best-BASE+0x40]),best):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=14: break
    print("\n".join(out))
print("")
print("=== 0x02F5D0DC 处是什么（验证是不是误判）===")
out=[]
for i in md.disasm(bytes(IMG[0x02F5D0D0-BASE:0x02F5D0D0-BASE+0x20]),0x02F5D0D0):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=8: break
print("\n".join(out))
w=struct.unpack_from("<I",IMG,0x02F5D0DC-BASE)[0]
print("   0x02F5D0DC 字 = 0x%08X"%w)
