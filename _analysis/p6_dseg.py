
import sys
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
vals=Counter(); sites=defaultdict(list)
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            if 0xD0000000<=v<0xF0000000:
                vals[v]+=1; sites[v].append(a)
rows=[(v,c) for v,c in vals.items() if c>=3]
rows.sort(key=lambda x:-x[1])
print("=== 0xD0000000..0xEFFFFFFF values with >=3 literal-load sites ===")
for v,c in rows[:30]:
    print("  %08X loads=%-3d first=%08X"%(v,c,min(sites[v])))
print()
vals2=Counter(); sites2=defaultdict(list)
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            if 0xF0000000<=v<0x100000000:
                vals2[v]+=1; sites2[v].append(a)
rows2=[(v,c) for v,c in vals2.items() if c>=4]
rows2.sort(key=lambda x:-x[1])
print("=== 0xF0000000+ values with >=4 sites (top 20) ===")
for v,c in rows2[:20]:
    print("  %08X loads=%-3d first=%08X"%(v,c,min(sites2[v])))
