
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
hits=[]
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0C000000)!=0x04000000: continue
    f=(w>>20)&0x3F
    if f not in (0x1C,0x1E,0x1D,0x1F): continue
    if (w & 0xFFF)!=0x258: continue
    L=(w>>20)&1
    hits.append((BASE+o,w,"load" if L else "store"))
print("ARM str/strb with imm12=0x258: %d"%len(hits))
for a,w,k in hits[:40]:
    print("   0x%08X  0x%08X  %s  Rn=%s Rd=%s"%(a,w,k,(w>>16)&0xF,(w>>12)&0xF))
