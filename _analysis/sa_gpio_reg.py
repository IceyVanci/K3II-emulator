
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
def W(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def nm(a):
    o = a - BASE
    if not (0 <= o < len(img)): return "?"
    e = img.find(b"\0", o)
    return img[o:e].decode("ascii","replace") if 0 <= e <= o+64 else "?"

print("=== 0x020D03A0..0x020D0470 (words) ===")
for a in range(0x020D03A0, 0x020D0470, 4):
    w = W(a)
    tag = ""
    if 0x020C0000 <= w < 0x02100000: tag = "  -> \"%s\"" % nm(w)
    print("  %08X = %08X%s" % (a, w, tag))

print()
print("=== 0x020D08F0..0x020D09A0 (words) around 0x020D0950 ===")
for a in range(0x020D08F0, 0x020D09A0, 4):
    w = W(a)
    tag = ""
    if 0x020C0000 <= w < 0x02100000: tag = "  -> \"%s\"" % nm(w)
    print("  %08X = %08X%s" % (a, w, tag))
