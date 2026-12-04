
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag=""):
    print("=== %s %08X ===" % (tag,a))
    off=a-BASE
    for i in md.disasm(IMG[off:off+n], a):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
dis(0x0215349C,0x30,"desc0")
dis(0x021534C4,0x30,"desc1")
dis(0x021534EC,0x30,"desc2")
