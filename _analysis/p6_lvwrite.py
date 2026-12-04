
import sys,struct,re
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
def memop(i):
    mn=i.mnemonic
    if not (mn.startswith("ldr") or mn.startswith("str")): return None
    m=re.match(r"^(r\d+|sb|sl|fp|ip|sp|lr|pc)(?:,\s*(r\d+|sb|sl|fp|ip|sp|lr|pc))?,\s*\[(r\d+|sb|sl|fp|ip|sp|lr|pc)(?:,\s*#(0x[0-9a-f]+|\d+))?\]", i.op_str)
    if not m or m.group(2): return None
    return (mn,m.group(3),(int(m.group(4),0) if m.group(4) else 0),m.group(1))
sites=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4 and u32(t)==0x20000000:
            sites.append((a,(w>>12)&0xF))
def analyze(a,rd0,limit=260):
    tracked={"r%d"%rd0}; acc=defaultdict(list); n=0
    for ad,by,mn,ops,i in dis(a+4, limit*4):
        n+=1
        if n>limit: break
        if mn=="bx" and ops=="lr": break
        if mn=="pop" and "pc" in ops: break
        if mn in ("mov","add") and ops.startswith("r"):
            parts=[p.strip() for p in ops.split(",")]
            if len(parts)==2 and parts[1] in tracked: tracked.add(parts[0])
        mo=memop(i)
        if mo and mo[1] in tracked: acc[mo[2]].append(mo[0])
    return acc
print("=== sites writing LVDS regs (0x100..0x130) ===")
for a,rd in sites:
    acc=analyze(a,rd)
    w=[off for off,mns in acc.items() if any(m.startswith("str") for m in mns)]
    lv=[o for o in w if 0x100<=o<0x140]
    if lv:
        fs=find_func_start(a,0x2000)
        fstart=fs[-1][0] if fs else None
        print("site %08X base=r%d func~%s writes=%s"%(a,rd,("%08X"%fstart) if fstart else "?", " ".join("+0x%03X"%o for o in sorted(w))))
