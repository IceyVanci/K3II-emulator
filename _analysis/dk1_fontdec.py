
"""找 "(Font Decoder)" / "(Icon Decoder)" 字符串的引用，定位字库解码器。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def txt(a,n=40):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<len(IMG) else ""
# 先精确定位两个串
for kw in (b"(Font Decoder)", b"(Icon Decoder)"):
    j=IMG.find(kw)
    print("%-16s @0x%08X"%(kw.decode(), BASE+j if j>=0 else 0))
print("")
# 看它们周围（可能是模块名表）
j=IMG.find(b"(Icon Decoder)")
a=BASE+j
print("=== 0x%08X 前后 200 字节 ==="%(a-60))
print(txt(a-60,200))
print("")
# 找引用这些地址的指针
def refs(lo,hi):
    out=[]
    for x in range(BASE,BASE+N-4,4):
        v=struct.unpack_from("<I",IMG,x-BASE)[0]
        if lo<=v<hi: out.append((x,v))
    return out
r=refs(a-0x40, a+0x80)
print("引用该区间的指针 %d 处："%len(r))
for x,v in r[:8]:
    print("   0x%08X -> 0x%08X"%(x,v))
