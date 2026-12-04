import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def imgu32(a): return int.from_bytes(img[a-BASE:a-BASE+4],"little")
litaddr=0x0212A9EC+8-0x600
g=imgu32(litaddr)
print("literal @0x%08X = 0x%08X (table global)" % (litaddr,g))
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cnt=u32(g); base=u32(g+4)
print("count=%s base=%s" % (cnt, hex(base) if base else base))
if base and cnt and cnt<80:
    for i in range(min(cnt,14)):
        e=base+i*0x20
        w=[u32(e+k) for k in range(0,0x20,4)]
        print("  [%2d] 0x%08X: %s" % (i,e," ".join("0x%08X"%(x or 0) for x in w)))
