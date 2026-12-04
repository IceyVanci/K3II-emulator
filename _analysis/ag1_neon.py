import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def w(a):
    o=a-BASE
    return struct.unpack("<I", IMG[o:o+4])[0] if 0<=o<=len(IMG)-4 else None
def find_start(x, limit=0x400):
    a=x
    for _ in range(limit):
        v=w(a)
        if v is not None and (v & 0xFFFF0000)==0xE92D0000 and (v & 0x4000): return a
        a-=4
    return None
s=find_start(0x024DD37C)
print("function containing 0x024DD37C starts at 0x%08X" % s if s else "not found")
if s:
    for i in md.disasm(IMG[s-BASE:s-BASE+0x80], s):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
    print("")
    cbs=[]
    for i in range(len(IMG)//4):
        v=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (v & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4
        d=v & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==s: cbs.append(a)
    print("callers of 0x%08X: %s" % (s,[hex(x) for x in cbs[:10]]))
