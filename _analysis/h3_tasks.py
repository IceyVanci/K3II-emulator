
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
dump(0x409F6800,0x60,"per-cpu 0x409F6820 附近")
dump(0x409F8000,0x140,"task block A (0x409F8008)")
dump(0x409F80F0,0x140,"task block B (0x409F80F8)")
print()
print("TPIDRPRW = 0x%08X" % S.read_tpidrprw(c))
