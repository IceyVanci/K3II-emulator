
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("vector table:")
for a in range(0x02000000, 0x02000040, 4):
    print("  [%08X] = %08X" % (a, u32(a)))
