
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for a in range(0x02000080, 0x02000090, 4):
    print("  [%08X] = %08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
for a in range(0x02000040, 0x02000048, 4):
    print("  [%08X] = %08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
