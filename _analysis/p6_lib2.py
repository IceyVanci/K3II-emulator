
import struct, sys
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def walk(a, end, show_all=False, stop_on_ret=True):
    out=[]
    while a < end:
        got=False
        for i in md.disasm(IMG[a-BASE:a-BASE+4], a):
            got=True
            out.append((i.address,i.mnemonic,i.op_str))
            a=i.address+4
            if stop_on_ret and (i.mnemonic=="bx" or (i.mnemonic=="pop" and "pc" in i.op_str) or (i.mnemonic=="ldm" and "pc" in i.op_str)):
                return out
        if not got:
            a+=4
    return out
