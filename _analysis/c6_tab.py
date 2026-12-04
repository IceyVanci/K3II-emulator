
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dump(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    for i in range(n):
        a = start + i*4
        print("  %08X = %08X" % (a, w(a)))
dump(0x029DCF40, 60, "table near C600/C700")
print()
print("bytes 0x0297E430..0x0297E490:")
print(img[0x0297E430-BASE:0x0297E490-BASE].hex(" "))
