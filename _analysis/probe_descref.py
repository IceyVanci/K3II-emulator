
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x02153550, 0x02153570, 0x02153578, 0x02153518, 0x02153500):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X count=%-3d sites=%s" % (v, len(hits), ["%08X"%h for h in hits[:10]]))
