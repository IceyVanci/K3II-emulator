
"""确认重音字母：0x6A=Ç、0x7C=Ó 等特殊槽位。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dec(bs, accents=None):
    accents=accents or {0x6A:"Ç",0x7C:"Ó",0x6E:"É",0x6F:"È",0x69:"À",0x7B:"Ü",0x7D:"Ö",0x7E:"Ä"}
    out=[]; first=True
    for b in bs:
        if b==0: break
        c=(b+0x1E)&0xFF if first else ((b-2)&0xFF if b>=0x40 else (b+0x1E)&0xFF)
        first=False
        if c in accents: out.append(accents[c])
        else: out.append(chr(c) if 32<=c<127 else "[%02X]"%c)
    return "".join(out)
tests=[(0x02DE6137,"法语 FRANCAIS"),(0x02DF6CF0,"葡语 候选"),(0x02DF15CC,"葡语 FRANJA")]
for a,label in tests:
    raw=IMG[a-BASE:a-BASE+18]
    print("0x%08X %s"%(a,label))
    print("   原始: %s"%raw.hex(" "))
    print("   解码: %s"%dec(raw))
print("")
# 扫出所有含 0x6c / 0x7e 的串，看它们在什么词里
import re
cnt={}
for off in range(0,len(IMG)-4):
    pass
print("=== 在整份文本里统计特殊字节的出现次数（抽样）===")
for b in (0x6c,0x7e,0x6e,0x6f,0x69):
    n=IMG.count(bytes([b]))
    print("   字节 0x%02X 出现 %d 次 -> 解码为 0x%02X"%(b,n,(b-2)&0xFF))
