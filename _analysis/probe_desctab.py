
import sys, struct, collections
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
addrs = [0x20000000, 0x20030000, 0x20040000, 0x20050000, 0x20060000, 0x20070000,
         0x200A0000, 0x200C0000, 0x30011000, 0x30012000, 0x30070000, 0x30080000,
         0xC6000000, 0xC7000000]
pos = {}
for a in addrs:
    pat = struct.pack("<I", a)
    i = -1; hits = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        hits.append(BASE + i)
    pos[a] = hits
    print("%08X  count=%-4d sites=%s" % (a, len(hits), ["%08X"%h for h in hits[:6]]))
print()
# look for clusters: windows of 0x400 containing >=2 of these
band = collections.Counter()
for a, hits in pos.items():
    for h in hits:
        band[h >> 10] += 1
print("pages with >=2 of these addresses:")
for page, n in band.most_common(12):
    if n >= 2:
        print("   page 0x%08X (%d hits)" % (page << 10, n))
        for a, hits in pos.items():
            for h in hits:
                if h >> 10 == page:
                    print("       %08X -> %08X" % (h, a))
