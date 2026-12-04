import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
for tag, a, n in (("caller1 0x024D5858", 0x024D5850, 16),
                  ("caller2 0x02505580", 0x02505578, 16),
                  ("caller3 0x0251C894", 0x0251C88C, 16),
                  ("stackdepth 0x02712810", 0x02712810, 12)):
    print("=== %s ===" % tag)
    print(dis(a, n))
    print()
