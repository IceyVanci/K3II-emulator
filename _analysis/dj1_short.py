
"""查 "O-" 这个串的原始字节，弄清短串的编码。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
seg=IMG[0x02E4B000-BASE:0x02E4C000-BASE]
# 找所有 2 字节串
i=0; n=0
while i < len(seg) and n<10:
    j=seg.find(b"\x00", i)
    if j<0: break
    s=seg[i:j]
    if 1<=len(s)<=3:
        print("   0x%08X  原始 %s  (len=%d)"%(0x02E4B000+i, s.hex(" "), len(s)))
        n+=1
    i=j+1
print("")
print("=== 0x02E4B000 起 96 字节原始 ===")
print("   ", seg[:96].hex(" "))
print("   解码:", "".join(chr(c) if 32<=c<127 else "." for c in seg[:96]))
