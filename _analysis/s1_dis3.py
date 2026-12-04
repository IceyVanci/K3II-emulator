# -*- coding: utf-8 -*-
"""s1_dis3: resync-capable ARM disassembly (word by word) -> utf-8 file."""
import sys
from capstone import *
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
lo = int(sys.argv[1], 0); hi = int(sys.argv[2], 0); out = sys.argv[3]
f = open(out, "w", encoding="utf-8")
a = lo
while a < hi:
    chunk = data[a-BASE:a-BASE+4]
    ins = list(md.disasm(chunk, a))
    if ins:
        i = ins[0]
        f.write("  0x%08X: %-8s %s\n" % (i.address, i.mnemonic, i.op_str))
    else:
        f.write("  0x%08X: .word    0x%08X\n" % (a, int.from_bytes(chunk, "little")))
    a += 4
f.close()
print(out, "written")
