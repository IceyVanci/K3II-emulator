
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x0269AA7C, 0x0269AA90, 0x0269AA7D, 0x02518AF8, 0x024C6164):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X literal count=%d sites=%s" % (v, len(hits), ["%08X"%h for h in hits[:6]]))
# movw/movt 组合：低 16 位
for v in (0x0269AA7C, 0x02518AF8):
    lo = v & 0xFFFF
    hi = (v >> 16) & 0xFFFF
    print("  scan movw #0x%04X / movt #0x%04X" % (lo, hi))
