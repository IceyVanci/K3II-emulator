
"""用类名表建立「类 → 代码」映射：找引用类名字符串的地方。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")

TARGETS = {
    "CSwitchService": 0x020D1487,
    "CDisplayService": 0x020D1535,
    "CMatrixSwitchService": 0x020D1B7D,
    "COperationDial": 0x020D1410,
    "CGPIODriver": 0x020D11A7,
    "CDisplayDataManager": 0x020D19D6,
    "CStatusLcdDriver": 0x020D1686,
}
# 名字串实际起点（表里给的是长度字节之后？）——先按表内地址找指针
def ptrs(t):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    return out
for name, addr in TARGETS.items():
    ps = ptrs(addr)
    print("%-24s 名字@0x%08X  指针引用 %d 个 %s" % (
        name, addr, len(ps), [("0x%08X"%p) for p in ps[:6]]))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 对第一个有引用的类，看引用点上下文
for name, addr in TARGETS.items():
    ps=ptrs(addr)
    if not ps: continue
    p=ps[0]
    print("=== %s 的引用点 0x%08X 附近 ==="%(name,p))
    start=p-0x40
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
        mark="  <<<" if i.address==p else ""
        print("0x%08X  %-9s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
        if n>=22: break
    print("")
    break
