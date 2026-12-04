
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
        got = False
        for i in md.disasm(data[p-BASE:p-BASE+4], p):
            print("%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)); got = True
        if not got:
            print("%08X  .word    0x%08X" % (p, rd32(p) or 0))
        p += 4
    print()

dis(0x0202C840, 0x0202C910, "GPIO device helpers 0x202C840-0x202C910")

print("=== 字面量搜索 0x01002400 / 0x020DAC60 / 0x010026D8 ===")
targets = {0x01002400:"dst 0x01002400", 0x020DAC60:"src 0x020DAC60", 0x010026D8:"fn 0x010026D8",
           0x0000D898:"size 0xD898", 0x0100FC98:"end 0x0100FC98"}
for off in range(0, len(data)-4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if v in targets:
        print("  %08X : %s" % (off+BASE, targets[v]))
print()

print("=== 0x020DAC60 开头 64 字节 ===")
o = 0x020DAC60 - BASE
print("  ", data[o:o+64].hex(" "))
print("=== 0x020DAC60+0x2D8 = 0x020DAF38 处 32 字节（对应 0x010026D8）===")
o2 = 0x020DAF38 - BASE
print("  ", data[o2:o2+32].hex(" "))
dis(0x020DAF38, 0x020DAFB8, "0x010026D8 的真实内容？")
