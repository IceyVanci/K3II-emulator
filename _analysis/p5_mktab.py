import json, collections
acc=json.load(open("_analysis/p5_acc.json"))
rows=[]
for k,v in acc.items():
    base=int(k,16)
    uniq=set((p,kk,o,w) for p,kk,o,w in v)
    pcs=sorted(set(p for p,kk,o,w in uniq))
    r=sum(1 for p,kk,o,w in uniq if kk=="R"); wr=len(uniq)-r
    offs=sorted(set(o for p,kk,o,w in uniq))
    rows.append((len(pcs),len(uniq),base,r,wr,offs,pcs))
rows.sort(key=lambda x:(-x[0], x[2]))
print("| # | 基址 | 访问点数 | R/W | 涉及偏移数 | 偏移(hex) | 代表访问点(PC) |")
print("|---|---|---|---|---|---|---|")
for i,(npc,n,base,r,wr,offs,pcs) in enumerate(rows[:20],1):
    print("| %d | 0x%08X | %d | %d/%d | %d | %s | %s |" % (i,base,npc,r,wr,len(offs),
        " ".join("%X"%o for o in offs[:10])+("…" if len(offs)>10 else ""),
        " ".join("%08X"%p for p in pcs[:4])))
print()
print("--- 0x3xxxxxxx subset ---")
print("| 基址 | 访问点数 | R/W | 偏移 |")
print("|---|---|---|---|")
for npc,n,base,r,wr,offs,pcs in rows:
    if 0x30000000<=base<0x40000000:
        print("| 0x%08X | %d | %d/%d | %s |" % (base,npc,r,wr," ".join("%X"%o for o in offs[:12])))
print()
print("total bases:", len(rows), " total distinct access sites:", sum(r[0] for r in rows))
print("bases in 0x3:", sum(1 for r in rows if 0x30000000<=r[2]<0x40000000))
print("bases in 0xD:", sum(1 for r in rows if 0xD0000000<=r[2]<0xE0000000))
