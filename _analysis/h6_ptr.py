
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def dump(a,n,tag):
    print("--- %s 0x%08X ---" % (tag,a))
    for k in range(0,n,16):
        try: b=bytes(uc.mem_read(a+k,16))
        except Exception: print("   unmapped"); break
        print("   %08X: %s  |%s|" % (a+k," ".join("%02x"%x for x in b),
              "".join(chr(x) if 32<=x<127 else "." for x in b)))
dump(0x404B07C0,0x50,"EMTsk 的 +0x0C 指向 0x404B07CC")
dump(0x40B2F8F0,0x50,"id=3 的 +0x0C 指向 0x40B2F900")
dump(0x404A3C70,0x50,"id=4 的 +0x0C 指向 0x404A3C84")
