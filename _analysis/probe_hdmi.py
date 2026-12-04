
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for s in (b"HDMI", b"MultiImageProcessUnit", b"SRIC Handshake", b"IO_HDMI"):
    i = -1; hits = []
    while True:
        i = img.find(s, i+1)
        if i < 0: break
        hits.append(BASE+i)
    print("%r count=%d first=%s" % (s, len(hits), ["%08X"%h for h in hits[:5]]))
print()
for a in (0x0254649D, 0x028248F8, 0x029DCFD4):
    print("  0x%08X ctx=%r" % (a, img[a-BASE-40:a-BASE+60]))
