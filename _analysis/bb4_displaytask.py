import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TB=0x409F8008; STR=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("%4s %-12s %-12s %-12s %-12s" % ("slot","entry","obj","vtable","main"))
for n in range(89):
    a=TB+n*STR
    if not u32(a+0x24): continue
    obj=u32(a+0x0C); vt=u32(obj) if obj else None; main=u32(vt+8) if vt else None
    mark=""
    if vt and 0x02700000<=vt<0x02740000: mark="   <<< vtable in display module region"
    if main and 0x02700000<=main<0x02740000: mark+="   <<< main in display module region"
    print("%4d 0x%08X 0x%08X 0x%08X 0x%08X%s" % (n,u32(a+0x24) or 0,obj or 0,vt or 0,main or 0,mark))
