
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def dump(a0, a1):
    b = img[a0-BASE:a1-BASE]
    out = []
    cur = bytearray()
    start = a0
    for i, c in enumerate(b):
        if 32 <= c < 127:
            if not cur: start = a0 + i
            cur.append(c)
        else:
            if len(cur) >= 3:
                out.append((start, bytes(cur).decode()))
            cur = bytearray()
    if len(cur) >= 3:
        out.append((start, bytes(cur).decode()))
    return out
print("=== strings 0x022ED500 .. 0x022ED800 ===")
for a, s in dump(0x022ED500, 0x022ED800):
    print("  %08X  %r" % (a, s))
