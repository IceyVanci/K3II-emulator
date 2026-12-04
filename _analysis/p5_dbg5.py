import struct
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== pool words used by 0x0203007C..0x020300F0 block ===")
for a in range(0x02030A8C, 0x02030B10, 4):
    print("  0x%08X = 0x%08X" % (a, w(a)))
print()
print("=== 0x0273D120 pool ===")
for a in range(0x0273D118, 0x0273D130, 4):
    print("  0x%08X = 0x%08X" % (a, w(a)))
print()
print("=== what are 0x02030A8C.. ? check nearby strings ===")
s = img[0x02030A00-BASE:0x02030B40-BASE]
print(repr(s))
