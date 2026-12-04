import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        m=" <<<" if i.address in (0x02714F98,0x02704C84,0x027479B4,0x027479EC) else ""
        print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
dis(0x02714F70,0x50,"strb 0x44 in display page")
dis(0x02704C60,0x50,"strb 0x44 at 0x02704C84")
