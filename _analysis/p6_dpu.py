
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib import *
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
refs=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x028F0000:
        refs.append((a,(a+8+ror(w&0xFF,((w>>8)&0xF)*2))&0xFFFFFFFF))
    elif (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4: refs.append((a,u32(t)))
def look(t,label,back=0x20,n=0x60):
    print("\n##### %s @%08X : %r"%(label,t,IMG[t-BASE:t-BASE+60].split(b"\x00")[0].decode('latin1')))
    hit=[a for a,x in refs if x==t]
    print("   sites:",["%08X"%a for a in hit])
    for a in hit[:2]:
        show(a-back,n)
look(0x269AA7C,"DPU Com TIMEOUT")
look(0x2518AF6,"DPU ACCESS conflicted")
