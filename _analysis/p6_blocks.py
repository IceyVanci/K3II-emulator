
import sys,re
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
strs=[(m.start()+BASE, m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{6,}", IMG)]
# register dump table strings: "NAME.FIELD   --- 0x%08x" or "IO_X.F -- 0x%08x"
rx=re.compile(r"^([A-Z][A-Z0-9_]+)\.([A-Z0-9_]+)\s*-+\s*0x%0?1?[68]x")
blocks=Counter(); samples=defaultdict(list)
for a,s in strs:
    m=rx.match(s.strip())
    if m:
        blocks[m.group(1)]+=1
        if len(samples[m.group(1)])<2: samples[m.group(1)].append((a,s))
print("block names in 'IO-style' dump tables:")
for b,c in blocks.most_common(40):
    print("  %-14s %4d   first=%08X %r"%(b,c,samples[b][0][0],samples[b][0][1][:70]))
print()
# refs near 0x2666038
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
found=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x028F0000:
        t=(a+8+ror(w&0xFF,((w>>8)&0xF)*2))&0xFFFFFFFF
        if 0x2665F00<=t<0x2666200: found.append(("adr",a,t))
    elif (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            if 0x2665F00<=v<0x2666200: found.append(("ldr",a,v))
print("refs into 0x2665F00..0x2666200:",len(found))
for k,a,t in found[:20]: print("   %s %08X -> %08X"%(k,a,t))
