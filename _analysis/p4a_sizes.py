
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N=len(img)//4
words = struct.unpack_from("<%dI"%N, img, 0)
for val in (0x3D400000, 0x3F800000, 0x00800000, 0x00100000, 0x00200000):
    hits=[BASE+i*4 for i,w in enumerate(words) if w==val]
    print("== %08X : %d hits ==" % (val, len(hits)))
    for h in hits[:24]:
        o=h-BASE
        around = struct.unpack_from("<7I", img, o-12)
        print("   @%08X  ctx[-3..+3]: %s" % (h, " ".join("%08X"%x for x in around)))
    print()
