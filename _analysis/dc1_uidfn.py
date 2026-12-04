
"""找指向界面定义表（0x0297F000/0x029A5000 等）的指针，定位 UI 渲染器。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def refs_to(lo,hi):
    out=[]
    for a in range(BASE,BASE+N-4,4):
        v=struct.unpack_from("<I",IMG,a-BASE)[0]
        if lo<=v<hi: out.append((a,v))
    return out
for lo,hi,lbl in [(0x0297F000,0x02980000,"0x0297F000 表"),(0x029A5000,0x029A6000,"0x029A5000 表")]:
    r=refs_to(lo,hi)
    print("%s：被 %d 处引用"%(lbl,len(r)))
    pg=collections.Counter(a>>12 for a,_ in r)
    for p_,n in pg.most_common(5):
        print("   引用点所在页 0x%05X000  %d"%(p_,n))
    for a,v in r[:6]:
        print("   0x%08X -> 0x%08X"%(a,v))
    print("")
# 再找 "font" 关键词（原样与 -2 解码）
import re
def dec(d):
    b=bytearray()
    for c in d:
        if 65<=c<=90: b.append((c-65-2)%26+65)
        elif 97<=c<=122: b.append((c-97-2)%26+97)
        else: b.append(c)
    return bytes(b)
D=dec(IMG)
for kw in (b"ont", b"FONT", b"Font"):
    n=IMG.count(kw); n2=D.count(kw)
    print("关键词 %-6s 原样 %d 次，-2 解码后 %d 次"%(kw.decode(),n,n2))
