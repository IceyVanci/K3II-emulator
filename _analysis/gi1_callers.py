
"""找 0x0213F0C8 / 0x0213F068 / 0x0213F138 / 0x0213F190 的调用者。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def callers(tgt):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & 0xFF000000)!=0xEB000000: continue
        off=w & 0xFFFFFF
        if off & 0x800000: off -= 0x1000000
        if a+8+off*4==tgt: out.append(a)
    return out
for t in (0x0213F068,0x0213F0C8,0x0213F138,0x0213F190,0x0213EBA4,0x021365E0):
    c=callers(t)
    print("0x%08X 被调用 %2d 处: %s"%(t,len(c),", ".join("0x%08X"%x for x in c[:12])))
