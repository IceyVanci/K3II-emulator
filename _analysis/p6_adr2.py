
import struct,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
refs=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x028F0000:
        imm=ror(w&0xFFF, ((w>>8)&0xF)*2)
        refs.append(("adr",a,(a+8+imm)&0xFFFFFFFF))
    elif (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        refs.append(("ldr",a,(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF))
print("total pc-rel refs:",len(refs))
lo,hi=0x24C6100,0x24C6700
print("refs into %08X..%08X"%(lo,hi))
for k,a,t in sorted(refs,key=lambda x:x[2]):
    if lo<=t<hi:
        s=IMG[t-BASE:t-BASE+40].split(b"\x00")[0].decode('latin1','replace')
        print("  %-3s %08X -> %08X  %r"%(k,a,t,s))
