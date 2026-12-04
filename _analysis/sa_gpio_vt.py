
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
def W(a):
    o = a - BASE
    if o < 0 or o+4 > len(img): return None
    return struct.unpack_from("<I", img, o)[0]
def B(a,n):
    o = a - BASE
    return img[o:o+n] if 0 <= o and o+n <= len(img) else b""

print("image: base 0x%08X size 0x%X end 0x%08X" % (BASE, len(img), BASE+len(img)))
print()
print("=== image words 0x02A58B00..0x02A58BD0 ===")
for a in range(0x02A58B00, 0x02A58BD0, 4):
    w = W(a); note = ""
    if 0x02000000 <= w < BASE+len(img): note = "  <-- image ptr"
    print("  %08X = %08X%s" % (a, w, note))

print()
print("=== raw bytes 0x02A58B00..0x02A58BE0 (ascii) ===")
data = B(0x02A58B00, 0xE0)
for i in range(0, len(data), 16):
    chunk = data[i:i+16]
    hexs = " ".join("%02X"%c for c in chunk)
    asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
    print("  %08X  %-47s  %s" % (0x02A58B00+i, hexs, asc))
