
import struct, sys
img = open("_analysis/p0_image.bin","rb").read()
print("size", hex(len(img)), len(img))
BASE=0x02000000
# scan for literals in window [0x404A4000, 0x404A5000)
hits={}
for off in range(0, len(img)-4, 4):
    v = struct.unpack_from("<I", img, off)[0]
    if 0x404A4000 <= v < 0x404A5000:
        hits.setdefault(v, []).append(BASE+off)
for v in sorted(hits):
    print("%08X  n=%d  at %s" % (v, len(hits[v]), " ".join("%08X"%a for a in hits[v][:12])))
