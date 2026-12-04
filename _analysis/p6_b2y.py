
import sys,struct
sys.path.insert(0,r"_analysis")
from p6_lib import *
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
refs=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x028F0000:
        imm=ror(w&0xFF, ((w>>8)&0xF)*2)
        refs.append((a,(a+8+imm)&0xFFFFFFFF))
lo,hi=0x2551D00,0x2556000
sub=[(a,t) for a,t in refs if lo<=t<hi]
print("refs into IO_B2Y name table:",len(sub))
print("first ref:",hex(sub[0][0]) if sub else None, "last:",hex(sub[-1][0]) if sub else None)
# print the disassembly around the first 30 refs
for a,t in sub[:14]:
    print("---- site %08X -> %08X %r"%(a,t,IMG[t-BASE:t-BASE+40].split(b"\x00")[0].decode('latin1')))
    show(a-0x20,0x2C)
    print()
