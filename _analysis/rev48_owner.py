
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for start,n,label in ((0x024F1780,10,"0x024F1780 单例取用?"),(0x024F1790,30,"0x024F1790 owner 初始化")):
    print("=== %s ==="%label)
    k=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+n*4+16]),start):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); k+=1
        if k>=n: break
    print("")
print("=== 0x4041E878 在镜像里作为字面量出现的位置 ===")
import struct
for v in (0x4041E878,0x4041E8D8,0x404A7820,0x4041E8D0):
    pat=struct.pack("<I",v); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("   0x%08X: %s"%(v, ", ".join("0x%08X"%x for x in out[:8]) or "无"))
