import json, collections
d=json.load(open("_analysis/p5_index.json"))
lit=d["lit"]; adr=d["adr"]; mw=d["movwt"]
def in_ranges(v): return (0x30000000<=v<0x40000000) or (0xD0000000<=v<0xE0000000)
c=collections.Counter()
sites=collections.defaultdict(list)
for s,r,v,t in lit:
    if in_ranges(v):
        c[v]+=1; sites[v].append((s,r,t))
print("distinct in-range literal values:", len(c), " total sites:", sum(c.values()))
print()
print("=== TOP 30 ===")
for v,n in c.most_common(30):
    print("  0x%08X  n=%-3d  %s" % (v,n," ".join("%08X"%s for s,r,t in sites[v][:10])))
print()
print("=== storage-target checks: is the string address materialised? ===")
vals=collections.Counter(v for s,r,v,t in lit)
for t in (0x0275AC64,0x0272F248,0x027314CC,0x0271F328,0x0271F398,0x027A7996,0x029E3E10,0x020D192B):
    print("  0x%08X  lit-count=%d  adr=%s  movwt=%s" % (t, vals.get(t,0),
        [ "%08X"%s for s,x in adr if x==t], ["%08X"%s for s,r,v in mw if v==t]))
print()
print("=== distinct values 0x30000000..0x3FFFFFFF ===")
for v in sorted(x for x in c if x<0x40000000): print("  0x%08X x%d" % (v,c[v]))
print()
print("=== distinct values 0xD0000000..0xDFFFFFFF (first 60) ===")
ds=[v for v in c if v>=0xD0000000]
print("  count:", len(ds))
for v in sorted(ds)[:60]: print("  0x%08X x%d  %s" % (v,c[v]," ".join("%08X"%s for s,r,t in sites[v][:6])))
