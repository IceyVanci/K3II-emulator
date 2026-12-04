
import struct, sys, collections
IMG="_analysis/p0_image.bin"
BASE=0x02000000
img=open(IMG,"rb").read()
n=len(img)
print("image len %d (0x%X), VA range %08X..%08X" % (n,n,BASE,BASE+n))

# ---- 1. all 4-byte aligned words in 0x30010000..0x3001FFFF
hits=collections.defaultdict(list)   # value -> [va,...]
pages=collections.Counter()
lo,hi=0x30010000,0x30020000
for off in range(0,n-3,4):
    v=struct.unpack_from("<I",img,off)[0]
    if lo<=v<hi:
        hits[v].append(off+BASE); pages[v&0xFFFFF000]+=1
vals=collections.Counter({v:len(a) for v,a in hits.items()})
print("\n=== distinct values in 0x3001xxxx: %d ; total occurrences: %d ===" % (len(vals), sum(vals.values())))
print("--- per page ---")
for p,c in sorted(pages.items()):
    print("  page %08X : %d" % (p,c))
print("--- values (count>=2), full list) ---")
for v,c in sorted(vals.items(), key=lambda kv:-kv[1]):
    if c>=2:
        locs=hits[v]
        print("  %08X x%-3d  first=%08X" % (v,c,locs[0]))
print("--- values with count==1: how many, and page histogram ---")
one=[v for v,c in vals.items() if c==1]
print("  count=%d" % len(one))
