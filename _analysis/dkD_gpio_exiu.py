
"""dkD: (1) C-Core GPIO 助手 0x202c88c 的极性；(2) 全镜像扫 EXIU 基址 0xFFF6Fxxx 引用。"""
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

dis(0x0202C840, 0x0202C910, "GPIO 设备助手族")

print("=== 字面量里出现 0xFFF6Fxxx（EXIU）的单元 ===")
n = 0
for off in range(0, len(data)-4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if 0xFFF00000 <= v < 0xFFF80000:
        print("%08X = %08X" % (off+BASE, v)); n += 1
print("total", n)
