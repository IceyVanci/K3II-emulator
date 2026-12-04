
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib2 import *
seq=walk(0x24C6520,0x24C6700,stop_on_ret=False)
last=None
for ad,mn,ops in seq:
    if mn=="add" and ops.startswith("r0, r4, #"):
        last=ops.split("#")[1]
    if mn=="add" and "pc" in ops:
        # adr
        w=int.from_bytes(IMG[ad-BASE:ad-BASE+4],"little")
        imm=w&0xFF; rot=((w>>8)&0xF)*2
        rot%=32
        imm=((imm>>rot)|(imm<<(32-rot)))&0xFFFFFFFF if rot else imm
        t=(ad+8+imm)&0xFFFFFFFF
        s=IMG[t-BASE:t-BASE+40].split(b"\x00")[0].decode('latin1','replace')
        print("%08X off=%s  -> %08X %r"%(ad,("+0x"+last) if last else "?",t,s))
        last=None
