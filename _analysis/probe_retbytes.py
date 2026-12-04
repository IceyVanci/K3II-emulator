
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for a in (0x022EC2D0, 0x022EC2D4, 0x022EC2D8, 0x022EC2DC):
    w = struct.unpack_from("<I", img, a-BASE)[0]
    print("  %08X  bytes=%s" % (a, img[a-BASE:a-BASE+4].hex(" ")))
