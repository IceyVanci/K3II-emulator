
import struct,sys
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
refs=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            refs.append((a,t,v))
print("literal loads:",len(refs))
vals=Counter(v for _,_,v in refs)
sites=defaultdict(list)
for a,t,v in refs: sites[v].append(a)
def rng(v):
    if 0x20000000<=v<0x30000000: return "0x2xxx"
    if 0x30000000<=v<0x40000000: return "0x3xxx"
    if 0x40000000<=v<0xC0000000: return "DRAM"
    if 0xC0000000<=v<0xD0000000: return "0xCxxx"
    if 0xD0000000<=v<0xE0000000: return "0xDxxx"
    if 0xE0000000<=v<0xF0000000: return "0xExxx"
    if 0xF0000000<=v<0x100000000: return "0xFxxx"
    return None
buckets=Counter()
for v,c in vals.items():
    r=rng(v)
    if r: buckets[r]+=c
print("literal-load value buckets:",dict(buckets))
for want in ("0x2xxx","0x3xxx","0xCxxx","0xDxxx","0xFxxx","DRAM"):
    print("\n=== %s : page-aligned values with >=2 load sites ==="%want)
    rows=[(v,c) for v,c in vals.items() if rng(v)==want and c>=2]
    rows.sort(key=lambda x:-x[1])
    for v,c in rows[:40]:
        print("  %08X  loads=%-4d first=%08X  sites[:4]=%s"%(v,c,min(sites[v])," ".join("%08X"%s for s in sorted(sites[v])[:4])))
