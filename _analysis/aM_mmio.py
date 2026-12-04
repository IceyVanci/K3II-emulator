
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
mmio = []
for start, span in ((0x026C2550, 0x700), (0x026C0000, 0x3000)):
    pass
# 扫描 0x026C2500..0x026C2D00 里的字面量
import collections
found = collections.Counter()
lo, hi = 0x026C2500, 0x026C2D00
off = lo - BASE
for i in md.disasm(img[off:off+(hi-lo)], lo):
    if i.mnemonic == "ldr" and "[pc," in i.op_str:
        try:
            imm = int(i.op_str.split("#")[-1].rstrip("]"), 0)
        except Exception:
            continue
        la = i.address + 8 + imm
        v = W(la)
        if v >= 0x20000000:
            found[v] += 1
print("指到 >=0x20000000 的字面量（可能是 MMIO）:")
for v, n in found.most_common(12):
    print("   0x%08X  x%d" % (v, n))
