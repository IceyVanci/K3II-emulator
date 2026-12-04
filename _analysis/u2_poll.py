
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
dis(0x0213F590,0x20,"0x0213F594/98")
dis(0x0212A410,0x30,"轮询函数 A 0x0212A420")
dis(0x0212C81C,0x30,"轮询函数 B 0x0212C82C")
