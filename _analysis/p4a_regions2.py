
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dw(a): return struct.unpack_from("<I", img, a-BASE)[0]
N=len(img)//4
words = struct.unpack_from("<%dI"%N, img, 0)
sites=[]
for i,w in enumerate(words):
    if (w>>25)&7==5:
        cond=w>>28
        if cond==0xF: continue
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        tgt=(BASE+i*4+8+imm*4)&0xFFFFFFFF
        if tgt==0x026EFC64: sites.append(BASE+i*4)
sites.sort()
def klass_of(a):
    for back in range(4, 48, 4):
        w=dw(a-back)
        if (w & 0xFFFFF000)==0xE3A02000:
            k=w&0xFFF; rot=((k>>8)&0xF)*2; v=k&0xFF
            return ((v>>rot)|(v<<(32-rot)))&0xFFFFFFFF if rot else v, a-back
        if (w>>25)&7==5: break
    return None,None
print("sites with klass in (0,1,5):")
for a in sites:
    k,src = klass_of(a)
    if k in (0,1,5):
        print("  call @%08X klass=%s (mov@%08X)" % (a,k,src))
        for i in md.disasm(img[a-BASE-32:a-BASE+8], a-32):
            print("      %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
        print()
