
import struct, re
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def findconst(v):
    b = struct.pack("<I", v)
    out=[]; i=0
    while True:
        i = img.find(b, i)
        if i<0: break
        out.append(BASE+i); i+=1
    return out
for v in [0xC6000000,0xC7000000,0xC5000000,0xC8000000,0xC6000204,0xC7000204,0xC600002C,0xC700002C]:
    r = findconst(v)
    print("%08X  n=%d  %s" % (v, len(r), " ".join("%08X"%a for a in r[:40])))
print()
# word-aligned only
def findconst_al(v):
    return [a for a in findconst(v) if a%4==0]
for v in [0xC6000000,0xC7000000]:
    print("aligned %08X -> %s" % (v, " ".join("%08X"%a for a in findconst_al(v))))
