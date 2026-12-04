
"""找 FRAN?AIS 的编码字节，确定重音字母的编码方式。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
# 'F'-0x1E=0x28, 'R'+2=0x54, 'A'+2=0x43, 'N'+2=0x50
pat=bytes([0x28,0x54,0x43,0x50])
i=0
found=[]
while True:
    j=IMG.find(pat,i)
    if j<0: break
    found.append(j); i=j+1
print("找到 %d 处 FRAN 编码："%len(found))
def dec(bs):
    out=[]; first=True
    for b in bs:
        if b==0: break
        c=(b+0x1E)&0xFF if first else ((b-2)&0xFF if b>=0x40 else (b+0x1E)&0xFF)
        first=False
        out.append(c)
    return "".join(chr(c) if 32<=c<127 else "[%02X]"%c for c in out)
for off in found[:8]:
    raw=IMG[off:off+14]
    print("  0x%08X: %s  -> %s"%(BASE+off, raw.hex(" "), dec(raw)))
