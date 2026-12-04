
import struct, re
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
def W(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def finds(dw):
    pat = struct.pack("<I", dw); i=-1; out=[]
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        out.append(BASE+i)
    return out

for t in (0x020D11A7, 0x020D11A9, 0x020D1940, 0x020D1942, 0x020D1720):
    r = finds(t)
    print("dword 0x%08X referenced at: %s" % (t, ["%08X"%x for x in r[:10]]))

print()
print("=== region 0x020D1100..0x020D11F0 ===")
data = img[0x020D1100-BASE:0x020D1200-BASE]
for i in range(0, len(data), 16):
    c = data[i:i+16]
    print("  %08X  %-47s  %s" % (0x020D1100+i, " ".join("%02X"%b for b in c),
          "".join(chr(b) if 32 <= b < 127 else "." for b in c)))
print()
print("=== full ascii strings 0x020D1000..0x020D2400 (with addr) ===")
seg = img[0x020D1000-BASE:0x020D2400-BASE]
for m in re.finditer(rb"[ -~]{4,}", seg):
    print("  %08X  %s" % (0x020D1000 + m.start(), m.group().decode()))
