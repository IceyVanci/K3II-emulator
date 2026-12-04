
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
snap=S.read("_checkpoints/boot.k3s")
pages=sorted(p<<12 for p in snap.pages)
print("快照脏页 %d 个（%.2f MB）" % (len(pages), len(pages)*4096/1048576))
# 找连续段
runs=[]
if pages:
    s=pages[0]; prev=pages[0]
    for a in pages[1:]:
        if a==prev+0x1000: prev=a; continue
        runs.append((s,prev)); s=a; prev=a
    runs.append((s,prev))
runs.sort(key=lambda r:-(r[1]-r[0]))
print()
print("最大的连续段（前 12）:")
for s,e in runs[:12]:
    print("   0x%08X .. 0x%08X   %6d 页 (%.2f MB)" % (s,e,(e-s)//0x1000+1,(e-s+0x1000)/1048576))
print()
print("按区域统计:")
from collections import Counter
cnt=Counter()
for a in pages:
    if a>=0x02000000 and a<0x03100000: cnt["镜像区 0x020x_xxxx"]+=1
    elif 0x40000000<=a<0x42000000: cnt["DRAM 0x40xx_xxxx"]+=1
    elif a>=0xC0000000: cnt["外设 0xCxxx+"]+=1
    else: cnt["其它 0x%08X 段"%(a&0xFF000000)]+=1
for k,v in cnt.most_common():
    print("   %-24s %d 页" % (k,v))
