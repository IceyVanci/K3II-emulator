
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
for lbl,lit in [("max_class (0x02151F54 -> +0x318)",0x02151F54+8+0x318),
                ("err_ptr  (0x02151F48 -> +0x320)",0x02151F48+8+0x320),
                ("err_ptr2 (0x02151F5C -> +0x314)",0x02151F5C+8+0x314),
                ("table    (0x02151F90 -> +0x2e4)",0x02151F90+8+0x2e4)]:
    v=u32(lit)
    print("%-34s @0x%08X = 0x%08X"%(lbl,lit,v or 0))
tab=u32(0x02151F90+8+0x2e4)
maxc=u32(0x02151F54+8+0x318)
print("")
print("max_class = 0x%08X (%d)"%(maxc or 0,maxc or 0))
print("table     = 0x%08X"%(tab or 0))
if tab:
    for cls in (0x8036,0x8058,0x8034,0x8035,0x805B,0x802F,0x8030,0x802B):
        if maxc and cls>maxc:
            print("   class 0x%04X : **超过 max，直接返回错误**"%(cls))
            continue
        v=u32(tab+cls*4)
        print("   class 0x%04X -> 0x%08X"%(cls,v or 0))
