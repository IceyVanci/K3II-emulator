import struct, sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for v in (0x30080000,0x30080050,0x30080054):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<20:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    print("0x%08X literal at: %s" % (v,[hex(x) for x in out]))
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
dis(0x027071C0,0x60,"after the console banner, function 0x027071D8")
