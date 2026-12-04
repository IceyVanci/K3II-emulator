
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def hexd(a,n=48):
    b=IMG[a-BASE:a-BASE+n]
    out=[]
    for i in range(0,len(b),16):
        c=b[i:i+16]
        out.append("  0x%08X  %-47s |%s|"%(a+i," ".join("%02X"%x for x in c),
            "".join(chr(x) if 32<=x<127 else "." for x in c)))
    return "\n".join(out)
for a in [0x0243DD60,0x02447950,0x0244A620,0x02434A04]:
    print("--- bytes near 0x%08X ---"%a)
    print(hexd(a,32))
mdT=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
print("")
print("=== thumb disasm 0x0243DD40..0x0243DD80 ===")
for i in mdT.disasm(bytes(IMG[0x0243DD40-BASE:0x0243DD80-BASE]),0x0243DD40):
    print("   0x%08X  %-10s %s"%(i.address,i.mnemonic,i.op_str))
