
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from collections import Counter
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
        if tgt==0x026EFC64:
            sites.append(BASE+i*4)
sites.sort()
print("total alloc call sites:", len(sites))
cnt=Counter()
detail=[]
for a in sites:
    # walk back up to 10 instrs looking for mov r2,#imm
    k=None
    for back in range(4, 48, 4):
        addr=a-back
        w=dw(addr)
        # mov r2,#imm  (E3A02xxx) ; also mov r2, rN
        if (w & 0xFFFFF000)==0xE3A02000:
            k = w & 0xFFF
            # rotate: imm8 ror (2*rot)
            rot=((k>>8)&0xF)*2
            v=k&0xFF
            k=((v>>rot)|(v<<(32-rot)))&0xFFFFFFFF if rot else v
            break
        if (w>>25)&7==5:  # hit another branch -> stop
            break
    cnt[k]+=1
    detail.append((a,k))
print("klass distribution (None = not found in window):")
for k,v in sorted(cnt.items(), key=lambda kv:-kv[1]):
    print("   klass=%s : %d" % (k, v))
print()
for a,k in detail[:25]:
    print("   %08X  klass=%s" % (a,k))
