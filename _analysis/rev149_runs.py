
"""最后一项量测：镜像里有没有「连续多条都指向 0x01000000 段」的指针表？
（连续性是「这是函数表」的判据；散布的单个字多半是数据。）
"""
import sys, array
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
a=array.array("I")
raw=open("_analysis/p0_image.bin","rb").read()
a.frombytes(raw[:len(raw)//4*4])
BASE=0x02000000
runs=[]; cur=0
for i,v in enumerate(a):
    if 0x01000000 <= v < 0x01030000:
        cur+=1
    else:
        if cur>=3: runs.append((BASE+(i-cur)*4, cur))
        cur=0
if cur>=3: runs.append((BASE+(len(a)-cur)*4, cur))
runs.sort(key=lambda x:-x[1])
print("连续 >=3 个都指向 0x01000000 段的段: %d 个"%len(runs))
for off,n in runs[:12]:
    print("   0x%08X 起连续 %d 个"%(off,n))
