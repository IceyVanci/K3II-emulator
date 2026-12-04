
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def tag(v):
    if v is None: return ""
    if 0x02000000<=v<0x03000000: return "code/data"
    return ""
for lbl,c in [("(Icon Decoder) 表",0x0277F9B0),("(Font Decoder) 表",0x028C423C)]:
    print("=== %s 附近 @0x%08X ==="%(lbl,c))
    for d in range(-8,9):
        a=c+d*4
        v=u32(a)
        mark=""
        if v and 0x02000000<=v<0x03000000:
            o=v-BASE
            s=IMG[o:o+24]
            if all(32<=x<127 for x in s[:8]): mark="  → \"%s\""%s.split(b"\x00")[0].decode("ascii","replace")
        print("   0x%08X = 0x%08X%s"%(a,v or 0,mark))
    print("")
