
import struct
IMG = open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
for a in (0x0282AD18, 0x0282AD1C, 0x0282AD20, 0x0282AD24):
    print("0x%08X: 0x%08X" % (a, struct.unpack_from("<I", IMG, a-BASE)[0]))
