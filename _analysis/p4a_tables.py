
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def table(base, n, label):
    print("=== table %s @ %08X (%d entries) ===" % (label, base, n))
    for i in range(n):
        a = base + i*4
        v = u32(a)
        note = ""
        if 0x02000000 <= v < 0x03010000: note = "  code"
        elif v == 0: note = "  NULL"
        print("  [%d] %08X -> %08X%s" % (i, a, v, note))
    print()
table(0x02153C00, 16, "0x02153C00")
table(0x02153E24, 16, "0x02153E24")
table(0x02152EF0, 16, "0x02152EF0")
print("=== [0x02152230] = %08X" % u32(0x02152230))
print("=== [0x02152230..0x02152250] ===")
for a in range(0x02152230, 0x02152250, 4):
    print("  [%08X] = %08X" % (a, u32(a)))
