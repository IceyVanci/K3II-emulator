
import json
G=json.load(open('_analysis/re_f9_getters.json',encoding='utf-8'))
idx={}
for k,v in G.items():
    for a in v["addrs"]: idx[a]=(int(k,16),v["rw"],v["callers"])
want=[0x20000100,0x20000104,0x20000010,0x20003004,0x20001A28,0x20000128,0x2000012C,0x20022408,
      0x2002240C,0x20000110,0x20000114,0x2000010C,0x20022004,0x20022008,0x20004804,0x20004904,
      0x20005010,0x20001C08,0x20001D08,0x20004004]
for a in want:
    t=idx.get(a)
    print("%08X -> %s"%(a, ("entry %08X rw=%s callers=%s"%(t[0],t[1],",".join("%08X"%c for c in t[2][:4]))) if t else "NOT IN GROUPS"))
