
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== words 0x022ED600 .. 0x022ED6A0 ===")
for a in range(0x022ED600, 0x022ED6A0, 4):
    w = W(a)
    tag = ""
    if 0x02000000 <= w < 0x0300F000: tag = " <code/rodata>"
    elif 0x40000000 <= w < 0xC0000000: tag = " <ram#%06X>" % (w & 0xFFFFFF)
    print("  %08X = %08X%s" % (a, w, tag))
