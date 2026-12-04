import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== slot 66 main 0x02714E1C ===")
for i in md.disasm(IMG[0x02714E1C-BASE:0x02714E1C-BASE+0x80], 0x02714E1C):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
print("")
def callers(target):
    out=[]
    for i in range(len(IMG)//4):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4; d=w & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target: out.append(a)
    return out
print("callers of set() 0x0270B174:", [hex(x) for x in callers(0x0270B174)[:10]])
print("callers of setZero 0x0270B0C4:", [hex(x) for x in callers(0x0270B0C4)[:10]])
print("callers of memcpy 0x02712D1C:", [hex(x) for x in callers(0x02712D1C)[:10]])
