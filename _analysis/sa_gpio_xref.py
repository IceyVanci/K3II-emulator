
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
END = BASE + len(img)

def finds(dw):
    pat = struct.pack("<I", dw); i = -1; out = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        out.append(BASE + i)
    return out

for name, dw in [("vt0 0x02A58B3C", 0x02A58B3C), ("vt1 0x02A58B58", 0x02A58B58),
                 ("0x02703A18", 0x02703A18), ("0x02703B18", 0x02703B18),
                 ("0xD0002000", 0xD0002000), ("0xD0002100", 0xD0002100),
                 ("0xD0002200", 0xD0002200), ("0xD0002300", 0xD0002300),
                 ("0xD0002400", 0xD0002400)]:
    r = finds(dw)
    print("%-14s occurrences=%d  sites=%s" % (name, len(r), ["%08X"%x for x in r[:20]]))

print()
print("=== strings in image containing PinUnit / Pin / GPIO (case-insens substring of ascii/iscii) ===")
import re
# scan for ascii strings >=4 chars containing 'pin' (any case)
pat = re.compile(rb"[ -~]{4,}")
seen = []
for m in pat.finditer(img):
    s = m.group().decode("ascii", "replace")
    ls = s.lower()
    if ("pin" in ls or "gpio" in ls) and len(s) < 90:
        seen.append((BASE + m.start(), s))
print("matches: %d" % len(seen))
for a, s in seen[:120]:
    print("  %08X  %s" % (a, s))
