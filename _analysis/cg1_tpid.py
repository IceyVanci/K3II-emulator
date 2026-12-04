
"""找设置 TPIDRURO / TPIDRPRW 的 mcr 指令。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
hits=[]
for a in range(BASE,BASE+N-4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0xFFF0F000)!=0xEE00F000: continue   # coproc 15 且非 vmov 类
    ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+4]),a))
    if not ins: continue
    s=ins[0].mnemonic+" "+ins[0].op_str
    if ("c13" in s) and ("p15" in s):
        hits.append((a,s))
print("p15/c13 的 mcr/mrc：%d 条"%len(hits))
for a,s in hits[:20]:
    print("   0x%08X  %s"%(a,s))
