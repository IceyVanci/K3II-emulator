
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
snap=S.read("_checkpoints/boot.k3s")
keys=list(snap.pages.keys())
print("样例键:", [hex(k) for k in keys[:5]])
pages=sorted(keys)
print("脏页 %d 个（%.2f MB）" % (len(pages), len(pages)*4096/1048576))
runs=[]
s=pages[0]; prev=pages[0]
for a in pages[1:]:
    if a==prev+0x1000: prev=a; continue
    runs.append((s,prev)); s=a; prev=a
runs.append((s,prev))
runs.sort(key=lambda r:-(r[1]-r[0]))
print()
print("最大连续段（前 10）:")
for s,e in runs[:10]:
    print("   0x%08X .. 0x%08X  %5d 页 (%.2f MB)" % (s,e,(e-s)//0x1000+1,(e-s+0x1000)/1048576))
from collections import Counter
cnt=Counter()
for a in pages:
    if 0x02000000<=a<0x03100000: cnt["镜像区 0x02000000+"]+=1
    elif 0x40000000<=a<0x42000000: cnt["DRAM 0x40000000+"]+=1
    elif a>=0xC0000000: cnt["外设区 0xC0000000+"]+=1
    else: cnt["其它"]+=1
print()
for k,v in cnt.most_common(): print("   %-24s %d 页" % (k,v))
