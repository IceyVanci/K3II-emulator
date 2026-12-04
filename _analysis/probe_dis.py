
import sys
import capstone
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False

def dis(start, count, thumb=False):
    m = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    off = start - BASE
    code = img[off: off + count*4]
    out = []
    for i in m.disasm(code, start):
        out.append("  %08X  %-8s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out) >= count: break
    return "\n".join(out)

for name, s, c in [("IRQ path 0x02000044", 0x02000044, 24),
                   ("pre-reset 0x020001B0", 0x020001B0, 20),
                   ("VBAR setter 0x020B4D20", 0x020B4D20, 24)]:
    print("=== %s ===" % name)
    print(dis(s, c))
    print()
