import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cnt=u32(0x403080D8); base=u32(0x403080DC)
print("entries with nonzero +0x1C:")
for i in range(cnt):
    e=base+i*0x20
    v=u32(e+0x1C)
    if v:
        print("  [%3d] 0x%08X cond=0x%08X id=0x%08X link0=0x%08X +0x10=0x%08X" % (i,e,v,u32(e+8) or 0,u32(e) or 0,u32(e+0x10) or 0))
print("")
occupied=[i for i in range(cnt) if (u32(base+i*0x20) or 0) not in (0, base+i*0x20)]
print("entries linked to something other than self: %d" % len(occupied))
for i in occupied[:15]:
    e=base+i*0x20
    print("  [%3d] 0x%08X link=0x%08X id=0x%08X" % (i,e,u32(e) or 0,u32(e+8) or 0))
