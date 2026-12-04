
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def svc_scan(lo,hi):
    out=[]
    for a in range(lo,hi,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w>>24)==0xEF: out.append(("0x%08X"%a,"0x%08X"%w,(w&0xFFFFFF)))
    return out
for lo,hi,name in [(0x02672CE0,0x02673390,"LVS 构造 0x02672CE0.."),
                   (0x02673390,0x026735A4,"LV 初始化 0x02673390.."),
                   (0x026735A4,0x0267362C,"子函数 0x026735A4..")]:
    s=svc_scan(lo,hi)
    print("%s 范围 svc: %d 个  %s"%(name,len(s),s[:6]))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x026735A4 起（另一个 LV 子入口）===")
o=[]
for i in md.disasm(bytes(IMG[0x026735A4-BASE:0x026735A4-BASE+0x70]),0x026735A4):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(o)>=20: break
print("\n".join(o))
