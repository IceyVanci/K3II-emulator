
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def svcs(lo,hi):
    out=[]
    for a in range(lo,hi,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & 0x0F000000)==0x0F000000: out.append((a,w))
    return out
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# LVS 构造 0x02672CE0 的范围：先看它多大（找 pop {...pc} 结尾）
out=[]
for i in md.disasm(bytes(IMG[0x02672CE0-BASE:0x02672CE0-BASE+0x1200]),0x02672CE0):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if i.mnemonic.startswith("pop") and "pc" in i.op_str: break
print("0x02672CE0 长度约 %d 字节（到第一个 pop{...,pc}）"%(len(out)*4))
print("范围内 svc: %s"%(svcs(0x02672CE0,0x02672CE0+len(out)*4) or "无"))
print("")
out2=[]
for i in md.disasm(bytes(IMG[0x02673390-BASE:0x02673390-BASE+0x1200]),0x02673390):
    out2.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if i.mnemonic=="add" and i.op_str.startswith("sp, sp, #0x120"): break
print("0x02673390 长度约 %d 字节"%(len(out2)*4))
print("范围内 svc: %s"%(svcs(0x02673390,0x02673390+len(out2)*4) or "无"))
print("")
print("=== 0x02662C04（把显示对象写进 LVS+0x9758）===")
o=[]
for i in md.disasm(bytes(IMG[0x02662C04-BASE:0x02662C04-BASE+0x60]),0x02662C04):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o[:20]))
