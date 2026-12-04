
import struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
for name,lo,hi in [("display 0x02710000-0x02720000",0x02710000,0x02720000),
                   ("ui 0x02430000-0x02480000",0x02430000,0x02480000)]:
    hits=collections.Counter()
    where=collections.defaultdict(list)
    for a in range(lo,hi-3,4):
        v=struct.unpack_from("<I",IMG,a-BASE)[0]
        if dev(v):
            hits[v]+=1
            if len(where[v])<3: where[v].append(a)
    print("=== %s : %d distinct MMIO literals, %d total"%(name,len(hits),sum(hits.values())))
    for v,c in hits.most_common(30):
        print("    0x%08X  x%-4d at %s"%(v,c,", ".join("0x%08X"%x for x in where[v])))
    print("")
