
"""把 0x024F3000-0x024F5000（显示 HAL 层）引用的所有设备地址提取出来 = 显示寄存器映射。"""
import struct, collections
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
found=collections.defaultdict(list)
movw=collections.defaultdict(list)
lo,hi=0x024F3000,0x024F5000
for a in range(lo,hi,4):
    w=img32(a)
    if w is None: continue
    # ldr rX,[pc,#imm]
    if (w & 0x0F7F0000)==0x051F0000 and ((w>>12)&0xF)!=0xF:
        if (w>>23)&1:
            lit=a+8+(w & 0xFFF)
            v=img32(lit)
            if v is not None and dev(v): found[v].append(a)
    # movw rX,#imm16
    if (w>>20)&0xFF==0x30:
        imm=((w>>16)&0xF)<<12 | (w&0xFFF)
        if dev(imm): movw[imm].append(a)
        # movw + movt 组合：记录高半字
        if (imm<<16) and dev((imm<<16)):
            found[imm<<16].append(a)
print("=== 0x024F3000-0x024F5000 里的设备字面量（ldr）===")
for v in sorted(found, key=lambda x:-len(found[x])):
    print("   0x%08X  x%-3d  sites %s"%(v,len(found[v]),", ".join("0x%08X"%s for s in found[v][:5])))
print("")
print("=== movw 直接构造的设备基址 ===")
for v in sorted(movw, key=lambda x:-len(movw[x])):
    print("   0x%08X  x%-3d  sites %s"%(v,len(movw[v]),", ".join("0x%08X"%s for s in movw[v][:5])))
