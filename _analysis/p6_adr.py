
import struct,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
# scan for ADD Rd, pc, #imm  (E28Fx???)  and LDR Rd,[pc,#imm] (E59Fx???)
res=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0F7F0000)==0x028F0000:   # add Rd, pc, #imm (Rn=15, S=0)
        imm=ror(w&0xFFF, ((w>>8)&0xF)*2)
        tgt=(a+8+imm)&0xFFFFFFFF
        res.append(("adr",a,tgt))
    elif (w & 0x0F7F0000)==0x059F0000: # ldr Rd,[pc,#+/-imm]
        imm=w&0xFFF
        tgt=(a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
        res.append(("ldr",a,tgt))
lo,hi=0x24C6100,0x24C6420
print("pc-rel refs into 0x%08X..0x%08X:"%(lo,hi))
n=0
for kind,a,t in res:
    if lo<=t<hi:
        n+=1
        print("  %-4s %08X -> %08X  %r"%(kind,a,t,IMG[t-BASE:t-BASE+40].split(b"\x00")[0].decode('latin1','replace')))
print("total",n)
# also show what target 0x24C615D-ish looks like: print all refs into 0x24C6000..0x24C6180
print()
print("all refs into 0x24C6000..0x24C6160:")
for kind,a,t in res:
    if 0x24C6000<=t<0x24C6160:
        print("  %-4s %08X -> %08X"%(kind,a,t))
