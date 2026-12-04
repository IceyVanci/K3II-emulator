
"""看 0x0297F780-0x0297F820（这里出现指向 0x02A78A61 的指针）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else None
def txt(a,n=32):
    o=a-BASE
    if not (0<=o<len(IMG)): return ""
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n])
LO,HI=0x0297F770,0x0297F820
for a in range(LO,HI,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  -> "+txt(v,30)
    print("   0x%08X = 0x%08X%s"%(a,v,tag))
