
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def find(s):
    i = -1; out = []
    while True:
        i = img.find(s, i+1)
        if i < 0: break
        out.append(BASE+i)
    return out
for s in (b"DPU", b"CDpu", b"DPU Com", b"ACCESS conflict"):
    hits = find(s)
    print("%r count=%d first=%s" % (s, len(hits), ["%08X"%h for h in hits[:8]]))
print()
for a in (0x2518AF6, 0x269AA7C, 0x20D1798, 0x20D97FA):
    print("  0x%08X ctx=%r" % (a, img[a-BASE-24:a-BASE+40]))
