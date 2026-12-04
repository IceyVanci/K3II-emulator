
import struct, re
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
END = BASE + len(img)
def W(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None

TBL = 0x029D4DE8
print("=== 0x%08X: first 200 words ===" % TBL)
vals = [W(TBL+4*i) for i in range(200)]
for i in range(0, 200, 10):
    print("  +%3d  %s" % (i, " ".join("%3d"%v for v in vals[i:i+10])))
print()
print("values 0..164 monotonic?", all(vals[i] <= vals[i+1] for i in range(164)))
print("first=%s last=%s" % (vals[0], vals[164]))
print("distinct in 0..164:", len(set(vals[:165])))
print("equals i+38 ?", [i for i in range(165) if vals[i] != i+38][:20])

print()
print("=== raw bytes 0x029D4D80..0x029D4F80 dump (hex + ascii) ===")
data = img[TBL-BASE-0x80: TBL-BASE+0x180]
for i in range(0, len(data), 16):
    c = data[i:i+16]
    print("  %08X  %-47s  %s" % (TBL-0x80+i, " ".join("%02X"%b for b in c),
          "".join(chr(b) if 32 <= b < 127 else "." for b in c)))

print()
print("=== ascii strings in 0x029D4000..0x029D6000 ===")
seg = img[0x029D4000-BASE:0x029D6000-BASE]
for m in re.finditer(rb"[ -~]{5,}", seg):
    print("  %08X  %s" % (0x029D4000 + m.start(), m.group().decode()))
