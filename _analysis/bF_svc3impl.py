
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
SRC, DST = 0x020DAC60, 0x01002400
def img_of(addr):
    return SRC + (addr - DST)
for tgt in (0x0100F800, 0x0100F7F0):
    a = img_of(tgt)
    print("=== 运行期地址 0x%08X  == 镜像 0x%08X（SRAM 块内偏移 0x%X）===" % (tgt, a, tgt - DST))
    raw = data[a-BASE:a-BASE+0x50]
    print("  hex:", raw[:32].hex(" "))
    for i in md.disasm(raw, tgt):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()
