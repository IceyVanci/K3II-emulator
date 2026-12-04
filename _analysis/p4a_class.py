
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== 0x02153958 region, entries by class index (base 0x02153958) ===")
for i in range(0, 0x80):
    a = 0x02153958 + i*4
    v = u32(a)
    if v != 0xFFFFFFFF:
        print("  class %02X @ %08X -> %08X" % (i, a, v))
print()
print("=== 0x02173958 region (base+0x20000) non-FFFFFFFF ===")
for i in range(0, 0x80):
    a = 0x02173958 + i*4
    v = u32(a)
    if v != 0xFFFFFFFF:
        print("  class %02X @ %08X -> %08X" % (i, a, v))
print()
print("spot checks:")
for a in (0x02153A8C, 0x02153A88, 0x02153958, 0x02153A90):
    print("  [%08X] = %08X" % (a, u32(a)))
