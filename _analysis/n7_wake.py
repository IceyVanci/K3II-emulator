
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
dis(0x02139D70,0x60,"唤醒路径 0x02139DA8")
dis(0x021365E0,0x40,"0x021365F4 附近")
