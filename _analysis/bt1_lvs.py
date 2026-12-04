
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
def refs_lit(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for name,addr in [("LVS 构造 0x02672CE0",0x02672CE0),
                  ("LVS 相关 getter 0x026FB838",0x026FB838)]:
    c=callers(addr); l=refs_lit(addr)
    print("%s: 调用者 %d %s ; 字面量引用 %d %s"%(name,len(c),
        ", ".join("0x%08X"%x for x in c[:8]),len(l),", ".join("0x%08X"%x for x in l[:8])))
print("")
print("=== 0x02672CE0 前后（确认函数边界）===")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
out=[]
for i in md.disasm(bytes(IMG[0x02672CE0-BASE:0x02672CE0-BASE+0x60]),0x02672CE0):
    out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(out)>=22: break
print("\n".join(out))
