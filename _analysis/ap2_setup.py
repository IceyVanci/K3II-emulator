import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02570820..0x02570940 (setup writing +0x118/0x11C/0x120/0x124) ===")
for i in md.disasm(IMG[0x02570820-BASE:0x02570820-BASE+0x120], 0x02570820):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
