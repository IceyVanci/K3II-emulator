
"""找「谁遍历类描述表」：搜指向 0x020D0380..0x020D0F00 的字面量。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")

hits=[]
for target in range(0x020D0380, 0x020D0F00, 4):
    pat=struct.pack("<I",target)
    k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        hits.append((BASE+j, target)); k=j+1
print("指向表区的字面量: %d 个"%len(hits))
c=collections.Counter(t for _,t in hits)
print("最常被指向的表地址:", [("0x%08X"%t, n) for t,n in c.most_common(8)])
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 取最早出现的引用点，看它的上下文
for where,target in sorted(hits)[:3]:
    print("=== 引用点 0x%08X -> 0x%08X ==="%(where,target))
    start=where-0x40
    n=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x100]),start):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                v=u32(va) if BASE<=va<BASE+N else 0
                lit="   ; [0x%08X]=0x%08X"%(va,v)
            except Exception: pass
        mark="  <<<" if i.address==where else ""
        print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
        if n>=20: break
    print("")
