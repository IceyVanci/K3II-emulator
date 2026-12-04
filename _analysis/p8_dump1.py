import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
def B(a,n): return img[a-BASE:a-BASE+n]

print("=== words 0x0273D0A0 .. 0x0273D1B0 ===")
for a in range(0x0273D0A0, 0x0273D1B0, 4):
    w = W(a)
    tag = ""
    if 0x02000000 <= w < 0x03000000: tag = " <code/rodata>"
    elif 0x30000000 <= w < 0x31000000: tag = " <0x3xxxxxxx shadow>"
    elif 0xD0000000 <= w < 0xE0000000: tag = " <0xDxxx>"
    elif 0xF0000000 <= w: tag = " <mmio>"
    elif 0x40000000 <= w < 0xC0000000: tag = " <ram>"
    # print ascii
    asc = ""
    try:
        s = B(a,8)
        if all(32 <= c < 127 for c in s): asc = "  |%s|" % s.decode()
    except Exception: pass
    print("  %08X = %08X%-14s%s" % (a, w, tag, asc))

print()
print("=== ascii 0x0273D0C0 .. 0x0273D200 ===")
d = B(0x0273D0C0, 0x140)
for i in range(0, len(d), 16):
    chunk = d[i:i+16]
    print("  %08X  %-47s  |%s|" % (0x0273D0C0+i, chunk.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
