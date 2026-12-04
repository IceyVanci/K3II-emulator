
"""在显示 HAL 区找「往 +0x78/+0x7C 写东西」的代码 = 注册函数。"""
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x024F3000-0x024F5200 内 imm=0x7C / 0x78 的 str ===")
for a in range(0x024F3000,0x024F5200,4):
    w=img32(a)
    if w is None: continue
    # str rX,[rY,#imm12] : bits25:20 = 0b010 P U B W L
    if (w & 0x0C000000)!=0x04000000: continue
    f=(w>>20)&0x3F
    if f not in (0x1C,0x1E): continue      # P=1,U=1,W=0,L=0 (byte or word)
    imm=w & 0xFFF
    if imm in (0x78,0x7C):
        ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+4]),a))
        s=("%-8s %s"%(ins[0].mnemonic,ins[0].op_str)) if ins else "?"
        print("   0x%08X  %s"%(a,s))
print("")
print("=== 全镜像里 imm=0x7C 的 strb/str 出现在哪些区域 ===")
import collections
reg=collections.Counter()
for a in range(BASE,BASE+N-4,4):
    w=img32(a)
    if (w & 0x0C000000)!=0x04000000: continue
    f=(w>>20)&0x3F
    if f not in (0x1C,0x1E): continue
    if (w & 0xFFF)==0x7C: reg["0x%05X"%(a>>16)]+=1
for k,v in reg.most_common(12): print("   %s  x%d"%(k,v))
