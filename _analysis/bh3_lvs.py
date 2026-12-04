import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def find_start(x, limit=0x600):
    a=x
    for _ in range(limit):
        w=int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000): return a
        a-=4
    return None
def callers(target):
    out=[]
    for i in range(len(IMG)//4):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4; d=w & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target: out.append(a)
    return out
s=find_start(0x02665840)
print("function containing 0x02665840 starts at 0x%08X" % s if s else "not found")
if s:
    print("callers of 0x%08X: %s" % (s,[hex(x) for x in callers(s)[:10]]))
    print("")
    print("=== function head 0x%08X ===" % s)
    for i in md.disasm(IMG[s-BASE:s-BASE+0x70], s):
        print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
