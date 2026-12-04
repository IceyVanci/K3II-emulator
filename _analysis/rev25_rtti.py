
"""读 vtable 旁边的 RTTI 名字串。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def cstr(a, maxn=96):
    out=[]
    for i in range(maxn):
        b=IMG[a-BASE+i]
        if b==0: break
        out.append(chr(b) if 32<=b<127 else ".")
    return "".join(out)
for a in (0x0297C8EC,0x0297C8E0,0x0297C894,0x0297C898,0x0297C88C,0x0297C158,0x0297C138,
          0x02976290,0x02976294,0x029762A4,0x029762C0,0x02976344):
    print("0x%08X: %r"%(a, cstr(a)))
print("")
print("=== 0x02A730F8-0x02A7311C 各槽对应函数的前 6 条 ===")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
for slot in range(0x02A730F8,0x02A73120,4):
    v=u32(slot)
    print("--- 槽 0x%08X -> 0x%08X ---"%(slot,v))
    if 0x02000000<=v<0x03000000:
        n=0
        for i in md.disasm(bytes(IMG[v-BASE:v-BASE+24]),v):
            print("    0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
            if n>=5: break
    else:
        print("    (非代码)")
