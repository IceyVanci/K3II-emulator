
"""找遍历类描述表的代码：搜指向 0x020D0300..0x020D0F00 的指针，排除表自身区域。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")

TBL_LO, TBL_HI = 0x020D0300, 0x020D0F00
out=[]
for target in range(TBL_LO, TBL_HI, 4):
    pat=struct.pack("<I",target)
    k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        where=BASE+j
        # 排除表自身与名字区、以及数据段 0x020D5xxx
        if not (0x020D0000 <= where < 0x020D3000):
            out.append((where,target))
        k=j+1
print("表外引用: %d 个"%len(out))
for where,target in out[:20]:
    print("   0x%08X -> 0x%08X"%(where,target))
print("")
if out:
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    where,target=out[0]
    start=where-0x60
    print("=== 0x%08X（指向 0x%08X）附近 ==="%(where,target))
    n=0
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x120]),start):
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
        if n>=24: break
