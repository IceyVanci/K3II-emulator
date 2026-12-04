
"""找引用 "Development Menu1" 等字符串的代码，定位开发菜单绘制函数。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v,name in [(0x0283798C,"Development Menu1"),(0x028381C0,"Development Menu2"),
               (0x0285D960,"Development Menu5"),(0x02837998,"Menu1 变体"),
               (0x02A7894C,"Test Item0"),(0x02A78A10,"Icon Test")]:
    s=find(v)
    print("%-18s 0x%08X 被引用 %d 处: %s"%(name,v,len(s),", ".join("0x%08X"%x for x in s[:5])))
print("")
# 看 Development Menu1 前面那段代码的调用者
# 该串在 0x0283798C，前面 0x48 字节是代码（以 pop {..,pc} 结束）
print("=== 0x02837940..0x02837990（紧邻 Menu1 的代码尾部）===")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x02837940-BASE:0x02837990-BASE]),0x02837940):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o))
