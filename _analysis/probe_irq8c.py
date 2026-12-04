
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("table @0x021532F4 (pointer list):")
n = 0
for i in range(24):
    v = W(0x021532F4 + i*4)
    if not (0x02000000 <= v < 0x0300F000):
        print("  [%2d] 0x%08X  <- stop (not code)" % (i, v)); break
    print("  [%2d] 0x%08X" % (i, v)); n += 1
print("code entries:", n)
