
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
        if v is not None and (v & 0xFFFF0000)==0xE92D0000 and (v & 0x4000):
            return a
        a-=4
    return None
s=find_start(0x022F0E98)
print("0x022F0E98 所在函数入口: 0x%08X" % s if s else "未找到")
if s:
    a=s; n=0x022F0EC0-s
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
