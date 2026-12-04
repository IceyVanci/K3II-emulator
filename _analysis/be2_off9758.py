
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for TARGET in (0x9758, 0xAC8C, 0xD258):
    sites=[]
    for a in range(BASE,BASE+N-3,4):
        w=img32(a)
        if (w>>20)&0xFF != 0x30: continue
        imm=((w>>16)&0xF)<<12 | (w&0xFFF)
        if imm==TARGET: sites.append(a)
    print("=== movw #0x%04X 命中 %d 处 ==="%(TARGET,len(sites)))
    for a in sites[:12]:
        print("  --- 站点 0x%08X ---"%a)
        s=a-0x28
        for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0x50]),s):
            mark=" <<<" if i.address==a else ""
            print("     0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,mark))
    print("")
