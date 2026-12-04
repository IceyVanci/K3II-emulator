
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for pat in (b"Root", b"Root\r\n", b"Command", b"DSP "):
    i = -1; hits = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        hits.append(BASE+i)
    print(pat, "count", len(hits), ["%08X"%a for a in hits[:8]])
i = img.find(b"Root")
if i>=0:
    s = img[i-60:i+80]
    print("context:", s)
