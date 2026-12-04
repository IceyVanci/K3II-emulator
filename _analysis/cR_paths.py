
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag=""):
    print("=== %s %08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
dis(0x02151A20,0x40,"0x2151A2C path")
dis(0x02151C30,0x40,"0x2151C34 IC entry")
dis(0x02000040,0x20,"vector")
