
"""检查「FRANjAIS」那条的原始字节，定位 Ç 的编码。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
a=0x02E6137
raw=IMG[a-BASE:a-BASE+16]
print("0x%08X 原始字节: %s"%(a, raw.hex(" ")))
print("作为字符:", "".join(chr(b) if 32<=b<127 else "." for b in raw))
# 按已知规则解码
def dec(bs):
    out=[]
    first=True
    for b in bs:
        if b==0: break
        if first:
            c=(b+0x1E)&0xFF; first=False
        else:
            c=(b-2)&0xFF if b>=0x40 else (b+0x1E)&0xFF
        out.append(c)
    return "".join(chr(c) if 32<=c<127 else "[%02X]"%c for c in out)
print("解码:", dec(raw))
print("")
# 找全大写 FRAN?AIS 形态
import re
for off in range(0,len(IMG)-12):
    if IMG[off:off+4]==b"\x46\x52\x41\x4e":  # "FRA N" 可能是位移后的
        pass
# 直接看多条法语的 Ç 位置
for a2 in (0x02E6137, 0x02DF0048, 0x02DF5733):
    raw=IMG[a2-BASE:a2-BASE+14]
    print("0x%08X: %s  -> %s"%(a2, raw.hex(" "), dec(raw)))
