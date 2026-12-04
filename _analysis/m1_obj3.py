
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
# 对象表 id=3 的块
ID3=0x409F81E8
print("对象 3 的表项: +0x00=0x%08X +0x04=0x%08X +0x08=%d +0x0C=0x%08X" % (
    u32(ID3), u32(ID3+4), u32(ID3+8), u32(ID3+0x0C)))
dump(0x40B2F900,0x60,"对象 3 的实体 0x40B2F900")
dump(0x02A58FC0,0x30,"实体 +0x00 指向的 0x02A58FD0")
dump(0x02A58310,0x30,"实体 +0x10 指向的 0x02A58320")
