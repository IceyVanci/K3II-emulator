
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
lo, hi = 0x02300200, 0x02301600
off = lo - BASE
vals = []
for i in md.disasm(img[off:off+(hi-lo)], lo):
    if i.mnemonic == "mov" and i.op_str.startswith("sb, #"):
        vals.append((i.address, i.op_str))
print("'mov sb,#imm' in builder:", len(vals))
for a, s in vals[:32]:
    print("   %08X  %s" % (a, s))
