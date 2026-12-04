
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== words 0x2674760..0x2674810 ===")
for a in range(0x2674760,0x2674810,4):
    v=u32(a)
    extra=""
    if 0x2666000<=v<0x2670000:
        extra=" <- str: %r"%IMG[v-BASE:v-BASE+48].split(b"\x00")[0].decode('latin1')
    elif 0x20000000<=v<0x30000000:
        extra=" <- addr"
    print("  %08X: %08X%s"%(a,v,extra))
print()
print("=== disasm around 0x2674760 refs: search literals/addr of 0x2674780..0x26747C0 ===")
for a in range(BASE,END-4,4):
    w=u32(a)
    if (w & 0x0FFF0000)==0x059F0000:
        imm=w&0xFFF
        t=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        if BASE<=t<END-4:
            v=u32(t)
            if 0x2674760<=v<0x2674810:
                print("  ldr site %08X -> %08X value %08X"%(a,t,v))
    if 0x0FFF0000 & w == 0x028F0000:
        import p6_lib as L
        imm=(w&0xFF)
        rot=((w>>8)&0xF)*2
        rot%=32
        imm=((imm>>rot)|(imm<<(32-rot)))&0xFFFFFFFF if rot else imm
        t=(a+8+imm)&0xFFFFFFFF
        if 0x2674760<=t<0x2674810: print("  adr site %08X -> %08X"%(a,t))
