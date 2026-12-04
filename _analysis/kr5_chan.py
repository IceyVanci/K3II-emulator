
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(lo,hi,label,maxn=400):
    print("=== %s 0x%08X..0x%08X ==="%(label,lo,hi))
    n=0
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        print("  0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
        if n>=maxn: break
    print("")
dis(0x2526600,0x25266c0,"SSIO 通道寄存器指针获取器")
dis(0x27071d0,0x27072b0,"注册表 manager 相关")
