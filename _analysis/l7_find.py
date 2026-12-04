
import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def w(a):
    o=a-BASE
    return struct.unpack("<I", IMG[o:o+4])[0] if 0<=o<=len(IMG)-4 else None
a=0x0213E97C
start=None
for _ in range(0x200):
    v=w(a)
    if v is not None and (v & 0xFFFF0000)==0xE92D0000 and (v & 0x4000):
        start=a; break
    a-=4
print("函数入口猜测: 0x%08X" % start if start else "未找到")
if start:
    n = 0x0213E97C-start+0x20
    for i in md.disasm(IMG[start-BASE:start-BASE+n], start):
        mark=" <<< 阻塞点" if i.address==0x0213E97C else ""
        print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, mark))
