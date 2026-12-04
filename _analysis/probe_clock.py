
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x17D78400, 400000000, 0x0BEBC200, 0x05F5E100):
    pat = struct.pack("<I", v & 0xFFFFFFFF)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X count=%-3d sites=%s" % (v & 0xFFFFFFFF, len(hits), ["%08X"%h for h in hits[:10]]))
