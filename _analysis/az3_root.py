import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for pat in (b"Root\r\n", b"Root>", b"Root"):
    out=[]; i=IMG.find(pat)
    while i>=0 and len(out)<12:
        out.append(BASE+i); i=IMG.find(pat,i+1)
    print("%r at %s" % (pat,[hex(x) for x in out]))
print("")
import sys
sys.path.insert(0,".")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== UART driver 0x027072C0..0x02707400 ===")
for i in md.disasm(IMG[0x027072C0-BASE:0x027072C0-BASE+0x140], 0x027072C0):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
