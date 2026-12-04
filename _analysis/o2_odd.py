
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def dump(a,n,tag):
    print("--- %s 0x%08X ---" % (tag,a))
    for k in range(0,n,16):
        b=bytes(uc.mem_read(a+k,16))
        print("   %08X: %s  |%s|" % (a+k," ".join("%02x"%x for x in b),
              "".join(chr(x) if 32<=x<127 else "." for x in b)))
for tag,a in (("对象 17（状态 8）",0x409F8F08), ("对象 83（状态 8）",0x409FCCE8), ("对象 20（状态 2）",0x409F91D8)):
    dump(a,0x60,tag)
