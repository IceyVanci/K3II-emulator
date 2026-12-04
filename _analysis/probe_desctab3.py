
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== 0x029963F0 .. 0x02996560 ===")
for a in range(0x029963F0, 0x02996560, 4):
    w = W(a)
    mark = ""
    if 0x20000000 <= w < 0x20100000: mark = "  <-- 0x200x base"
    if 0x30000000 <= w < 0x31000000: mark = "  <-- 0x300x base"
    print("  %08X = %08X%s" % (a, w, mark))
