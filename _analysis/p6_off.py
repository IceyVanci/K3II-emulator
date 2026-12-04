
import sys,struct
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *

def memop(i):
    """return (op,rn,imm,rd) for ldr/str family with imm, else None"""
    mn=i.mnemonic
    if not (mn.startswith("ldr") or mn.startswith("str")): return None
    ops=i.op_str
    import re
    m=re.match(r"^(r\d+|sb|sl|fp|ip|sp|lr|pc)(?:,\s*(r\d+|sb|sl|fp|ip|sp|lr|pc))?,\s*\[(r\d+|sb|sl|fp|ip|sp|lr|pc)(?:,\s*#(0x[0-9a-f]+|\d+))?\]", ops)
    if not m: return None
    rd=m.group(1)
    if m.group(2): return None   # post-index etc: skip
    rn=m.group(3); imm=int(m.group(4),0) if m.group(4) else 0
    return (mn,rn,imm,rd)

# find all literal loads of 0x20000000
sites=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4 and u32(t)==0x20000000:
            sites.append((a,(w>>12)&0xF))
print("sites loading 0x20000000:",len(sites))

offsets_w=Counter(); offsets_r=Counter()
report=[]
for a,rd0 in sites:
    base="r%d"%rd0
    tracked={base}
    acc=defaultdict(set)
    n=0
    for ad,by,mn,ops,i in dis(a+4, 200*4):
        n+=1
        if n>200: break
        if mn in ("bx",) and ops=="lr": break
        if mn=="pop" and "pc" in ops: break
        # register copies: mov rX, rY  where rY tracked
        if mn in ("mov","add") and ops.startswith("r") and "," in ops:
            parts=[p.strip() for p in ops.split(",")]
            if len(parts)==2 and parts[1] in tracked:
                tracked.add(parts[0])
        mo=memop(i)
        if mo and mo[1] in tracked:
            acc[mo[2]].add(mo[0])
    for off,mns in acc.items():
        for m in mns:
            if m.startswith("str"): offsets_w[off]+=1
            else: offsets_r[off]+=1
    report.append((a,sorted(acc.items())))
print("\n=== written offsets across all 0x20000000 users ===")
for off,c in sorted(offsets_w.items()):
    print("   +0x%03X  writes=%d  reads=%d"%(off,c,offsets_r.get(off,0)))
print("\n=== read-only offsets (top 40) ===")
for off,c in sorted(offsets_r.items())[:0]: pass
items=[(o,c) for o,c in offsets_r.items() if o not in offsets_w]
items.sort(key=lambda x:-x[1])
for off,c in items[:40]:
    print("   +0x%03X  reads=%d"%(off,c))
