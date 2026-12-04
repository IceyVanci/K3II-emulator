
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def IW(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def nm(a):
    o = a - BASE
    if not (0 <= o < len(img)): return None
    e = img.find(b"\0", o)
    if e < 0 or e - o > 80: return None
    s = img[o:e]
    if not s or any(c < 32 or c > 126 for c in s): return None
    return s.decode("ascii")

print("=== pool words 0x027072C0..0x027072E4 ===")
for a in range(0x027072C0, 0x027072E4, 4):
    w = IW(a)
    tag = ""
    s = nm(w) if (w and 0x02000000 <= w < 0x0300F000) else None
    if s: tag = "  -> \"%s\"" % s
    print("  %08X = %08X%s" % (a, w, tag))

off = 0x027072A0 - BASE
print()
print("=== 0x027072A0..0x027072E4 ===")
for i in md.disasm(img[off:off+0x44], 0x027072A0):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

print()
print("=== 0x022E36AC (factory/ctor with count=0x13f, size=0xC) ===")
off = 0x022E3670 - BASE
for i in md.disasm(img[off:off+0xA0], 0x022E3670):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
