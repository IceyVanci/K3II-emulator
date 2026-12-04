import sys, time, collections, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s pc=%s" % (st["instructions"], st["stop_reason"], st["pc"]))
recs = cpu.journal.records
print("journal records:", len(recs))
print("sample record:", recs[0] if recs else None)
# classify
kinds=collections.Counter()
for r in recs:
    kinds[getattr(r,"kind", "?")]+=1
print("journal kinds:", kinds)
dev=[]
for r in recs:
    k=getattr(r,"kind","")
    if k in ("R","W","FETCH"):
        dev.append(r)
print("device(access) records:", len(dev))
byaddr=collections.Counter()
for r in dev:
    a=int(r.addr,16) if isinstance(r.addr,str) else r.addr
    byaddr["%08X"%(a & 0xFFFFF000)]+=1
print("device access blocks:")
for k,v in byaddr.most_common(30): print("   %s x%d" % (k,v))
# reads filtered
rd=cpu.router.reads
print("\ntotal distinct read addresses:", len(rd))
for lo,hi,label in [(0x30000000,0x40000000,"0x3xxx"),(0xD0000000,0xE0000000,"0xDxxx"),
                    (0xC0000000,0xD0000000,"0xCxxx"),(0xF0000000,0x100000000,"0xFxxx"),
                    (0x20000000,0x30000000,"0x2xxx"),(0x00000000,0x02000000,"low")]:
    sel=[(a,c) for a,c in rd.items() if lo<=a<hi]
    print("  %s: %d distinct, %d total" % (label, len(sel), sum(c for a,c in sel)))
    for a,c in sorted(sel)[:25]:
        print("       %08X x%d" % (a,c))
json.dump({"dev":[[getattr(r,'pc',''),getattr(r,'addr',''),getattr(r,'kind',''),getattr(r,'size',0),getattr(r,'value',0),getattr(r,'ins',0)] for r in dev]},
          open("_analysis/p5_devlog.json","w"))
