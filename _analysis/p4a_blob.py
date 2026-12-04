
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== blob 0x02A841D8 .. 0x02A84504 (0x32C bytes) ===")
for a in range(0x02A841D8, 0x02A84504, 4):
    v = u32(a)
    note = ""
    if 0x02000000 <= v < 0x03010000: note = "  <-- image addr"
    elif 0x40000000 <= v < 0x41000000: note = "  <-- RAM addr"
    print("  [%08X] = %08X%s" % (a, v, note))
