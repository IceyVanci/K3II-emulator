
import struct, re
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
END=BASE+len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
md.detail=True
def u32(a): return struct.unpack_from("<I",IMG,a-BASE)[0]
def u16(a): return struct.unpack_from("<H",IMG,a-BASE)[0]
def dis(a,n):
    out=[]
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        out.append((i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic, i.op_str, i))
    return out
def show(a,n):
    for ad,by,mn,ops,_ in dis(a,n):
        print("%08X: %-12s %-8s %s"%(ad,by,mn,ops))
def find_func_start(addr, back=0x4000):
    """scan back for push{...,lr} or stmdb sp!,{...,lr}"""
    cands=[]
    lo=max(BASE, addr-back)
    for a in range(lo, addr, 4):
        w=u32(a)
        # STMFD sp!, {...,lr}  : cond 100 P U S W L Rn reglist ; Rn=13
        if (w & 0x0FFF0000)==0x092D0000 or (w&0x0FFF0000)==0x092D0000:
            pass
        if (w & 0x0E000000)==0x08000000 and (w&0x100000)==0 and (w&0x01000000):  # LDM/STM variant
            pass
        # simple robust: cond=AL(0xE) 1110 1001 0010 1101 = STMDB sp!  -> E92Dxxxx
        if (w & 0xFFFF0000)==0xE92D0000:
            cands.append((a,w))
        elif (w & 0xFFFF0000)==0xE52D0000:  # str lr,[sp,#-4]!
            cands.append((a,w))
    return cands
