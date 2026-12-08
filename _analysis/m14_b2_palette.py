
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
LT=0x029E399C
def w(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
print("调色板表 0x%08X 前 16 项：" % LT)
for i in range(16):
    print("  [%3d] = 0x%08X   (R%d G%d B%d A%d)" % ((i, w(LT+i*4)) + tuple((w(LT+i*4)>>s)&0xFF for s in (16,8,0,24))))
print("...")
for i in (0x7F, 0x80, 0xC0, 0xE0, 0xF0, 0xFF):
    v = w(LT+i*4)
    print("  [0x%02X] = 0x%08X   (R%d G%d B%d A%d)" % ((i, v) + tuple((v>>s)&0xFF for s in (16,8,0,24))))
# 找最亮的索引
best = max(range(256), key=lambda i: (w(LT+i*4)>>16)&0xFF if ((w(LT+i*4))&0xFFFFFF) else -1)
print("最亮索引：0x%02X = 0x%08X" % (best, w(LT+best*4)))
