
"""看层描述表 0x404A7900 的引用点上下文——谁负责登记图层。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n=24):
    out=[]
    o=a-0x20
    for i in md.disasm(bytes(IMG[o-BASE:o-BASE+n*4]),o):
        mark=" <<<" if i.address==a else ""
        out.append("  0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,mark))
    return "\n".join(out)
for a,label in [(0x024F3BF0,"0x404A7900 字面量"),(0x024F3C04,"0x404A7980 字面量A"),
                (0x024F3C18,"0x404A7A10 字面量"),(0x024F5050,"0x404A7980 字面量B")]:
    print("=== %s @0x%08X ==="%(label,a))
    print(dis(a))
    print("")
