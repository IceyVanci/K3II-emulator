
"""dkE: C-Core 里引用 EXIU 0xFFF6F000 的两处代码（0x0202E600 / 0x02302C6C）+ IRQ 表附近。"""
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
def dis(a, b, title):
    print("=== %s  %08X..%08X ===" % (title, a, b))
    p = a
    while p < b:
        ok = False
        for i in md.disasm(data[p-BASE:p-BASE+4], p):
            print("%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)); ok = True
        if not ok: print("%08X  .word    0x%08X" % (p, rd32(p) or 0))
        p += 4
    print()
# 引用点前后看
dis(0x0202E5C0, 0x0202E670, "0x0202E600 附近（引用 0xFFF6F000）")
dis(0x02301D00, 0x02301E20, "0x02301D3C 附近（notes 说这是按键 IRQ 通道）")
print("=== 0x0202E600 / 0x02302C6C 前后字面量池查证 ===")
for a in (0x0202E600, 0x02302C6C):
    print("%08X = %08X" % (a, rd32(a) or 0))
