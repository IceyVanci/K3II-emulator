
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
        if BASE<=t<END-4:
            refs.append((a,u32(t)))
def look(target,name,back=0x30,n=0x50):
    print("\n########## %s  string@%08X ##########"%(name,target))
    s=IMG[target-BASE:target-BASE+70].split(b"\x00")[0].decode('latin1')
    print("   text: %r"%s)
    hit=[a for a,t in refs if t==target]
    if not hit: print("   (no pc-relative ref)"); return
    for a in hit[:3]:
        print("   --- site %08X ---"%a)
        show(a-back,n)
for t,nm in [(0x266603A,"GetVramReadAddress"),(0x2666493,"IO_PRO.LVDS.LVDSTRG diag"),(0x2665D4,"PCLK_B2YST"),(0x26664854,"ID_NOTIFY_CALC_WB")]:
    look(t,nm)
