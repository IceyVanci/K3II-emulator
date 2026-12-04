import json, collections
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]
c=collections.Counter(); sites=collections.defaultdict(list)
for s,r,v,t in lit:
    if 0xC0000000<=v<0x100000000 or 0x20000000<=v<0x30000000:
        c[v]+=1; sites[v].append(s)
print("distinct MMIO-ish literal values (0x2xxx, 0xC..0xF):", len(c))
for v,n in sorted(c.items()):
    if c[v]>=1 and (0xC5000000<=v<0xD0000000 or 0x20000000<=v<0x30000000):
        print("  0x%08X x%-3d %s" % (v,n," ".join("%08X"%s for s in sites[v][:6])))
print()
print("=== all 0xC0000000..0xCFFFFFFF values (count) ===")
cs=[(v,c[v]) for v in c if 0xC0000000<=v<0xD0000000]
print("  distinct:", len(cs), " total sites:", sum(n for v,n in cs))
for v,n in sorted(cs)[:60]:
    print("  0x%08X x%-3d %s" % (v,n," ".join("%08X"%s for s in sites[v][:5])))
