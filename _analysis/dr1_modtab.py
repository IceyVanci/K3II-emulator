
"""模块描述表：0x028C41xx 附近有 "Font Decoder" 的名字指针，看它周围的结构。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
def txt(a,n=28):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<len(IMG) else ""
LO=0x028C41A0; HI=0x028C42C0
print("=== 0x%08X..0x%08X ==="%(LO,HI))
for a in range(LO,HI,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  -> "+txt(v,26)
    elif 0x02700000<=v<0x02A00000: tag="  (代码?)"
    print("   0x%08X = 0x%08X%s"%(a,v,tag))
