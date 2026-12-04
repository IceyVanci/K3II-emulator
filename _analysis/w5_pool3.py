import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for lo, hi, label in ((0x02128194, 0x02128270, "0x02128194 起"),
                      (0x02128180, 0x021281A0, "0x02128180 起（看边界）")):
    print("=" * 70); print(label); print("=" * 70)
    off = lo - BASE
    n = 0
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print("   （无法反汇编，是数据）")
