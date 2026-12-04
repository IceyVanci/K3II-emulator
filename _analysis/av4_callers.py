import sys
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def callers(target):
    out=[]
    n=len(IMG)//4
    for i in range(n):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4; d=w & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target: out.append(a)
    return out
for t in (0x02120BFC,0x02120B84,0x02120C74):
    print("callers of 0x%08X: %s" % (t,[hex(x) for x in callers(t)[:12]]))
print("")
print("what does 0x020085E8 do? first 0x60 bytes:")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for i in md.disasm(IMG[0x020085E8-BASE:0x020085E8-BASE+0x60], 0x020085E8):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
