
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== words 0x02153500 .. 0x021535A0 ===")
for a in range(0x02153500, 0x021535A0, 4):
    w = W(a)
    tag = ""
    if 0x02000000 <= w < 0x0300F000: tag = " <image>"
    elif 0x40000000 <= w < 0xC0000000: tag = " <ram>"
    elif 0xF0000000 <= w < 0xFFFFFFFF: tag = " <mmio>"
    print("  %08X = %08X%s" % (a, w, tag))
print()
print("=== strings 0x021534C0 .. 0x021535C0 ===")
b = img[0x021534C0-BASE:0x021535C0-BASE]
cur = bytearray(); start = 0
for i, c in enumerate(b):
    if 32 <= c < 127:
        if not cur: start = 0x021534C0 + i
        cur.append(c)
    else:
        if len(cur) >= 3: print("  %08X %r" % (start, bytes(cur).decode()))
        cur = bytearray()
