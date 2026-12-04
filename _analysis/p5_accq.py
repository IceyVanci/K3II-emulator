import json, collections
acc=json.load(open("_analysis/p5_acc.json"))
rows=[]
for k,v in acc.items():
    base=int(k,16)
    uniq=set((p,kk,o,w) for p,kk,o,w in v)
    pcs=set(p for p,kk,o,w in uniq)
    r=sum(1 for p,kk,o,w in uniq if kk=="R"); wr=len(uniq)-r
    offs=sorted(set(o for p,kk,o,w in uniq))
    rows.append((len(pcs), len(uniq), base, r, wr, offs, sorted(pcs)))
rows.sort(reverse=True)
print("total bases:", len(rows))
print()
print("=== TOP 20 by distinct access sites ===")
for npc,n,base,r,wr,offs,pcs in rows[:20]:
    print("  base=0x%08X  distinct_site=%-3d  accesses=%-3d  R=%d W=%d  n_offsets=%d" % (base,npc,n,r,wr,len(offs)))
    print("      offs: %s" % " ".join("%X"%o for o in offs[:20]))
    print("      pcs : %s" % " ".join("%08X"%p for p in pcs[:12]))
print()
print("=== bases in 0x30000000..0x3FFFFFFF, sorted by distinct sites ===")
for npc,n,base,r,wr,offs,pcs in rows:
    if 0x30000000<=base<0x40000000:
        print("  0x%08X  sites=%-3d R=%d W=%d  offs=%s" % (base,npc,r,wr," ".join("%X"%o for o in offs[:16])))
