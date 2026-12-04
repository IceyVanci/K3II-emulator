import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x022ED3B0..0x022ED430 ===")
for i in md.disasm(IMG[0x022ED3B0-BASE:0x022ED3B0-BASE+0x80], 0x022ED3B0):
    m=" <<<" if i.address==0x022ED3F0 else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
import struct
def callers(target):
    out=[]
    for i in range(len(IMG)//4):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w & 0x0F000000)!=0x0B000000: continue
        a=BASE+i*4; d=w & 0xFFFFFF
        if d & 0x800000: d-=0x1000000
        if ((a+8+d*4)&0xFFFFFFFF)==target: out.append(a)
    return out
print("")
print("callers of 0x022ED3EC (function start guess):", [hex(x) for x in callers(0x022ED3EC)[:10]])
print("callers of 0x022ED3E0:", [hex(x) for x in callers(0x022ED3E0)[:10]])
