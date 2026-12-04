
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
targets=[0x20000000,0x20000100,0x20000110,0x20000200,0x20000300,0x20022000,0x20022400,0xD0000000,0xD0001000,0x20001B00]
d={t:[] for t in targets}
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            if v in d: d[v].append(a)
for t in targets:
    print("%08X : %4d load sites; first=%s"%(t,len(d[t])," ".join("%08X"%x for x in d[t][:5])))
print()
# enclosing functions of the 3 call sites
for s in (0x266B6E4,0x26705DC,0x2672F80):
    fs=find_func_start(s,0x4000)
    print("call site %08X in func ~%08X"%(s,fs[-1][0] if fs else 0))
