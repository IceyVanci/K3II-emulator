
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("lit@022EC314 =", hex(w(0x022EC314)))
p = w(0x022EC314)
print("  [%08X] = %08X" % (p, w(p)))
tab = w(p)
print("  table base = %08X" % tab)
for i in range(0, 0x1C):
    v = w(tab + i*4)
    print("   idx %2d (0x%02X) -> %08X" % (i, i, v))
