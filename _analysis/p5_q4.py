import json, collections
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]
c=collections.Counter(); sites=collections.defaultdict(list)
for s,r,v,t in lit:
    if 0xC5000000<=v<0xD0000000:
        c[v]+=1; sites[v].append(s)
print("distinct 0xC5..0xCF literal values:", len(c), " sites:", sum(c.values()))
for v,n in sorted(c.items()):
    print("  0x%08X x%-3d %s" % (v,n," ".join("%08X"%s for s in sites[v][:8])))
