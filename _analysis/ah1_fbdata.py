import sys, collections
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=1_140_000_000)
dev=None
for d in c.router.devices:
    if d.name=="blk20a8": dev=d; break
print("device:", dev.name, hex(dev.base), hex(dev.size))
mem=bytes(dev.mem) if hasattr(dev,"mem") else b""
print("stored bytes: %d" % len(mem))
nz=[i for i,b in enumerate(mem) if b]
print("nonzero bytes: %d" % len(nz))
if nz:
    print("first nonzero offset: 0x%X  last: 0x%X" % (nz[0],nz[-1]))
    hi=collections.Counter(mem).most_common(8)
    print("byte histogram top8: %s" % hi)
    seg=mem[nz[0]:nz[-1]+1]
    print("segment length: %d bytes (%.1f KB)" % (len(seg),len(seg)/1024))
    print("first 64 bytes: %s" % seg[:64].hex())
