# -*- coding: utf-8 -*-
import json
BASE=0x02000000
idx=json.load(open("_analysis/sa_poll_index.json"))
BR={}
for s,t,k,c in idx["branches"]: BR.setdefault(t,[]).append((s,k,c))
s70=[s for s,k,c in BR.get(0x02703F70,[])]
in48=[s for s in s70 if 0x02300048 <= s < 0x023001A0]
print("0x02703F70 total sites:", len(s70), " inside 0x02300048:", len(in48))
print("  range:", hex(min(in48)), hex(max(in48)), " stride set:", sorted({in48[i+1]-in48[i] for i in range(len(in48)-1)}))
s28=[s for s,k,c in BR.get(0x02704028,[])]
inA0=[s for s in s28 if 0x023001A0 <= s < 0x02300300]
print("0x02704028 sites inside 0x023001A0:", len(inA0), hex(min(inA0)), hex(max(inA0)))
# per-host-function counts for 0x02704028
import collections
print()
print("== sites of 0x02704028 grouped by 0x200-aligned page owner (rough) ==")
c=collections.Counter()
for s in s28:
    c[s & 0xFFF000]+=1
for k,v in sorted(c.items()):
    print("   page %06X: %d"%(k,v))
