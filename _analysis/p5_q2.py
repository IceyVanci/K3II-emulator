import json, collections
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]; adr=d["adr"]
lo,hi=0x02710000,0x02765000
sel=[(s,r,v,t) for s,r,v,t in lit if lo<=s<hi]
print("literal sites in 0x02710000..0x02765000:", len(sel))
c=collections.Counter()
for s,r,v,t in sel: c[v]+=1
print("distinct values:", len(c))
# print only "interesting" values: MMIO-ish / code-ish addresses
for v,n in sorted(c.items()):
    tag=""
    if 0x02000000<=v<0x0300F000: tag="CODE/DATA-in-image"
    elif v>=0xC0000000 or v<0x40000000: tag="MMIO?"
    print("  0x%08X x%-3d %s" % (v,n,tag))
