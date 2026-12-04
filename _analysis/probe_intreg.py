
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x02152224, 0x0215221C, 0x02152214, 0x40308328):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X count=%d sites=%s" % (v, len(hits), ["%08X"%h for h in hits[:8]]))
