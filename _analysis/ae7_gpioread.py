import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        m=" <<<" if i.address in (0x02703B88,0x02703BB4,0x02703BD4,0x02703BF0,0x02703C50,0x02703C7C) else ""
        print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
dis(0x02703B40,0xB0,"GPIO read sites 0x02703B88..")
dis(0x024DD360,0x40,"the only real writer of 0x20A00000")
