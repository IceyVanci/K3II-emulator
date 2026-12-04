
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
        b=bytes(uc.mem_read(a+k,16))
        print("   %08X: %s  |%s|" % (a+k," ".join("%02x"%x for x in b),
              "".join(chr(x) if 32<=x<127 else "." for x in b)))
dump(0x02A57860,0xC0,"字符串/描述表附近")
print()
print("镜像里 0x2A57888 处的字:")
o=0x02A57888-0x02000000
import struct
for k in range(0,0x60,4):
    print("   0x%08X = 0x%08X" % (0x02A57888+k, struct.unpack("<I", img[o+k:o+k+4])[0]))
