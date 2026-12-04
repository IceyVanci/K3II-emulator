
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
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
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 找 0x026737A4 所在函数起点：向上找 push{...lr}
start=None
for a in range(0x02673600,0x026737A4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000):
        ins=list(md.disasm(bytes(IMG[a-BASE:0x026737B0-BASE]),a))
        if 0x026737A4 in set(i.address for i in ins): start=a
print("含 LVS 构造的函数起点 = 0x%08X"%(start or 0))
if start:
    c=callers(start)
    print("该函数调用者 %d: %s"%(len(c),", ".join("0x%08X"%x for x in c[:10])))
print("")
print("=== 0x026F681C（模式判定函数）===")
out=[]
for i in md.disasm(bytes(IMG[0x026F681C-BASE:0x026F681C-BASE+0x60]),0x026F681C):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=22: break
print("\n".join(out))
print("")
print("=== 模式为 1/2/3 时跳去的 0x02673944 ===")
out=[]
for i in md.disasm(bytes(IMG[0x02673944-BASE:0x02673944-BASE+0x50]),0x02673944):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=16: break
print("\n".join(out))
