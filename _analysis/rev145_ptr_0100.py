
"""镜像里有没有「指向 0x01000000 段的指针」？这能证明那段是什么。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
cnt=0; samples=[]
for t in range(0x01000000, 0x01030000, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        cnt+=1
        if len(samples)<15: samples.append((BASE+j,t))
        k=j+1
print("指向 0x01000000-0x01030000 的 32 位指针: %d 个"%cnt)
for w,t in samples:
    print("   0x%08X -> 0x%08X"%(w,t))
print("")
# 统计这些目标地址的分布
import collections
pages=collections.Counter()
for t in range(0x01000000, 0x01030000, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        pages[(t>>12)<<12]+=1; k=j+1
print("目标页分布:", [("0x%08X"%p,n) for p,n in sorted(pages.items())][:12])
