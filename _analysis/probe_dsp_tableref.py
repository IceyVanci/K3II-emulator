
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
lo, hi = 0x0273D100, 0x0273D1E0
hits = []
for off in range(0, len(img)-4, 4):
    v = struct.unpack_from("<I", img, off)[0]
    if lo <= v < hi:
        hits.append((BASE+off, v))
print("4-byte words pointing into 0x0273D100..0x0273D1E0:", len(hits))
for a, v in hits[:12]:
    print("   %08X = %08X" % (a, v))
print()
# 再看这个区域前面是什么结构
for a in range(0x0273D0E0, 0x0273D128, 4):
    print("  %08X = %08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
