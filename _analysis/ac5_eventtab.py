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
g=0x403080D8; cnt=u32(g); base=u32(g+4)
print("table @0x%08X count=%d base=0x%08X" % (g,cnt,base))
idx=(0x40A027E8-base)//0x20
print("condition obj 0x40A027E8 is entry index %d (1-based %d)" % (idx, idx+1))
print("")
for i in range(max(0,idx-3), min(cnt, idx+4)):
    e=base+i*0x20
    w=[u32(e+k) for k in range(0,0x20,4)]
    mark=" <<<" if e==0x40A027E8 else ""
    print("  [%3d] 0x%08X: %s%s" % (i,e," ".join("0x%08X"%(x or 0) for x in w),mark))
print("")
nonzero=sum(1 for i in range(cnt) if u32(base+i*0x20))
print("entries with nonzero +0x00: %d / %d" % (nonzero,cnt))
busy=sum(1 for i in range(cnt) if (u32(base+i*0x20+0x1C) or 0)!=0)
print("entries with nonzero condition word +0x1C: %d / %d" % (busy,cnt))
