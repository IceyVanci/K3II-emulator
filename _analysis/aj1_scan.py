import sys, struct, collections
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
from PIL import Image
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def rd(a,n):
    return bytes(uc.mem_read(a,n))
print("scanning DRAM 0x40B00000..0x40C80000 for image-like buffers (4KB pages, nonzero ratio + distinct words)")
best=[]
for pg in range(0x40B00000,0x40C80000,0x1000):
    try: b=rd(pg,0x1000)
    except Exception: continue
    nz=sum(1 for x in b if x)
    if nz<2048: continue
    best.append((pg,nz))
print("pages with >50%% nonzero: %d" % len(best))
runs=[]
cur=None
for pg,nz in best:
    if cur and pg==cur[1]+0x1000: cur[1]=pg
    else:
        if cur: runs.append(tuple(cur))
        cur=[pg,pg]
if cur: runs.append(tuple(cur))
print("contiguous runs:")
for lo,hi in runs:
    print("   0x%08X..0x%08X  %d KB" % (lo,hi+0x1000,(hi+0x1000-lo)//1024))
