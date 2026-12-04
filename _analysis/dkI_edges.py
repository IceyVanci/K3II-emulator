
"""dkI: 逐字核对 0x0209BFE8 的边沿写入顺序，以及 0x0209C0B4/0x0209C0FC/0x0209C140/0x0209C184 读的偏移。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("=== 0x0209BFE8 采样体的原始字 ===")
for a in range(0x0209BFF8, 0x0209C028, 4):
    v = w(a)
    txt = ""
    for i in md.disasm(struct.pack("<I", v), a):
        txt = "%-8s %s" % (i.mnemonic, i.op_str)
    print("%08X  %08X  %s" % (a, v, txt))
print()
print("=== 三个读取器各自读的 ldrb 偏移 ===")
for fn in (0x0209C0B4, 0x0209C0FC, 0x0209C140, 0x0209C184, 0x0209C1C8):
    found = None
    for a in range(fn, fn+0x50, 4):
        v = w(a)
        if (v & 0xFFF00FFF) == 0xE5D00000 or (v >> 24) == 0xE5:
            for i in md.disasm(struct.pack("<I", v), a):
                if i.mnemonic == "ldrb" and "#0x" in i.op_str:
                    found = (a, i.op_str)
    print("%08X -> %s" % (fn, found))
