import sys, collections
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=1_140_000_000)
dev=[d for d in c.router.devices if d.name=="blk20a8"][0]
mem=bytes(dev.mem)
words=[int.from_bytes(mem[i:i+4],"little") for i in range(0,len(mem),4)]
nz=[i for i,w in enumerate(words) if w]
print("nonzero 32-bit words: %d" % len(nz))
print("first word idx=0x%X  last=0x%X" % (nz[0],nz[-1]))
h=collections.Counter(words[i] for i in nz).most_common(10)
print("top word values: %s" % [(hex(v),n) for v,n in h])
print("")
span=nz[-1]-nz[0]+1
print("span words=%d  (x4 = %d bytes)" % (span, span*4))
for w4 in (246, 256, 288, 320, 368, 480, 512, 640, 720, 768, 800, 1024):
    if span % w4 == 0: print("   span divisible by %d -> height %d" % (w4, span//w4))
print("")
dense=[i for i in range(nz[0], nz[-1]+1) if words[i]]
print("of the span, %d words are nonzero (%.1f%%), %d are zero" % (len(dense), 100.0*len(dense)/span, span-len(dense)))
