
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(a0,a1,label=""):
    if label: print("=== %s  %08X..%08X ===" % (label,a0,a1))
    o0=a0-BASE
    for i in md.disasm(img[o0:o0+(a1-a0)], a0):
        print("  %08X  %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic+" "+i.op_str))
def w(a): return struct.unpack_from("<I",img,a-BASE)[0]
a0=int(sys.argv[1],16); a1=int(sys.argv[2],16)
dis(a0,a1)
