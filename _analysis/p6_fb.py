
import sys,re
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== '## CPro*Unit ##' banners ===")
for m in re.finditer(rb"##\s*C[A-Za-z0-9_]+Unit\s*##", IMG):
    print("   %08X %r"%(m.start()+BASE, m.group().decode('latin1')))
print()
print("=== literal-load values in DRAM range, sites within 0x24C0000..0x2700000 ===")
rows=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4 and 0x24C0000<=a<0x2700000:
            v=u32(t)
            if 0x40000000<=v<0xC0000000 and (v & 0x3FFFF)==0:
                rows.append((a,v))
print("count:",len(rows))
for a,v in rows[:60]:
    print("   site %08X -> %08X"%(a,v))
