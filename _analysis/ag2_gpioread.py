import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        m=" <<<" if i.address in (0x025710E0,0x025710F0) else ""
        print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
dis(0x025710A0,0x90,"GPIO real read site 0x025710E0")
