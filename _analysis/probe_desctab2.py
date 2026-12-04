
import sys, struct, collections
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]

print("=== 0x02A0D100 .. 0x02A0D160 (words) ===")
for a in range(0x02A0D100, 0x02A0D160, 4):
    print("  %08X = %08X" % (a, W(a)))
print()
fam = [0x20000000, 0x20030000, 0x20040000, 0x20050000, 0x20060000, 0x20070000, 0x200A0000, 0x200C0000]
pos = {}
for a in fam:
    pat = struct.pack("<I", a); i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    pos[a]=hits
band = collections.Counter()
for a,hits in pos.items():
    for h in hits: band[h>>8] += 1
print("0x200x family clusters (256-byte windows, >=2 distinct):")
for p,n in band.most_common(10):
    if n>=2:
        found=[]
        for a,hits in pos.items():
            for h in hits:
                if h>>8==p: found.append((h,a))
        found.sort()
        print("   window 0x%08X:" % (p<<8), ["%08X:%08X"%(h,a) for h,a in found])
