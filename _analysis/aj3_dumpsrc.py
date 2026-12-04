import sys, struct
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
for a in (0x40C22D88,0x40C22DA8,0x40B10000):
    b=bytes(uc.mem_read(a,64))
    words=struct.unpack("<16I", b)
    print("0x%08X: %s" % (a," ".join("0x%08X"%w for w in words)))
