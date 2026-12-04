
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
base=u32(0x404A7A8C)
print("SVC 分派表基址 = 0x%08X"%(base or 0))
for k in range(0,0x20):
    v=u32(base+k*4)
    mark=""
    if k==6: mark="  <<< svc #6"
    if v and 0x02000000<=v<0x02A00000: mark+="  (code)"
    print("   [%2d] 0x%08X%s"%(k,v or 0,mark))
