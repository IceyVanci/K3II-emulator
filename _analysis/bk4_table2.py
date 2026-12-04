
import sys, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
g=0x404A7A8C
p=u32(g)
print("*(0x%08X) = 0x%08X"%(g,p or 0))
base=u32(p) if p else None
print("表基址 *(0x%08X) = 0x%08X"%(p or 0,base or 0))
if base:
    for k in range(4,0x1c):
        v=u32(base+k*4)
        mark="  <<< svc #6" if k==6 else ""
        print("   [%2d] 0x%08X%s"%(k,v or 0,mark))
