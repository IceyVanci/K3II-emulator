
"""最后一击：找遍历 0x020D2FF0 注册表的代码。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
found=[]
for t in range(0x020D2F00, 0x020D3400, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        found.append((BASE+j,t)); k=j+1
print("指向 0x020D2F00-0x020D3400 的字面量: %d 个"%len(found))
for w,t in found[:20]:
    print("   0x%08X -> 0x%08X"%(w,t))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
seen=set()
for w,t in found[:4]:
    s=(w-0x40)&~3
    if s in seen: continue
    seen.add(s)
    print("=== 0x%08X 附近（引用 0x%08X）==="%(w,t))
    n=0
    for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0x100]),s):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        mark="  <<<" if i.address==w else ""
        print("0x%08X  %-8s %s%s%s"%(i.address,i.mnemonic,i.op_str,lit,mark)); n+=1
        if n>=18: break
    print("")
