
"""看文本库前面有没有资源容器头（0x02DD0000-0x02DDE000）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
for base in (0x02DD0000,0x02DDC000,0x02D80000,0x02DC0000):
    print("=== 0x%08X 起 32 字 ==="%base)
    vals=[u32(base+4*k) for k in range(16)]
    print("   ", " ".join("%08X"%v for v in vals))
    raw=IMG[base-BASE:base-BASE+32]
    print("   文本:", "".join(chr(c) if 32<=c<127 else "." for c in raw))
    print("")
# 找常见容器魔数
for magic,name in [(b"PENTAX","PENTAX"),(b"RES\0","RES"),(b"RSRC","RSRC"),(b"FONT","FONT"),(b"ICON","ICON"),(b"LZ","LZ"),(b"\x89PNG","PNG")]:
    n=IMG.count(magic)
    if n: print("魔数 %-8s 出现 %d 次"%(name,n))
