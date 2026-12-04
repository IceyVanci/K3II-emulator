
"""看界面定义表 0x0297F600-0x0297F800 的结构（433 个字符串指针都在这些表里）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else None
def txt(a,n=40):
    o=a-BASE
    if not (0<=o<len(IMG)): return ""
    s=IMG[o:o+n]
    return "".join(chr(c) if 32<=c<127 else "." for c in s)
LO,HI=0x0297F600,0x0297F6C0
print("=== 0x%08X..0x%08X 原始 32 位字 + 指针解读 ==="%(LO,HI))
for a in range(LO,HI,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  -> 文本: "+txt(v,28)
    elif 0x40400000<=v<0x42000000: tag="  (RAM 指针)"
    print("   0x%08X = 0x%08X%s"%(a,v,tag))
