
import sys, time
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
t0=time.time()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=20_000_000)
t1=time.time()
print("boot to 20M: %.1f s, ins=%d" % (t1-t0, c.ins))
mu=c.mu
# scan DRAM in 64KB blocks, count nonzero
BASE, SIZE = 0x40000000, 0x80000000
BLK=0x10000
nz=0; total=0
sample=[]
t2=time.time()
a=BASE
while a < 0xC0000000:
    try:
        b=mu.mem_read(a,BLK)
        total+=1
        if any(b):
            nz+=1
            if len(sample)<8: sample.append(a)
    except Exception:
        pass
    a+=BLK
t3=time.time()
print("scanned %d x 64KB in %.1f s ; nonzero blocks=%d (%.1f MB)" % (total, t3-t2, nz, nz*BLK/1048576))
print("first nonzero blocks:", [hex(x) for x in sample])
print("router writes=%d reads_distinct=%d" % (c.router.writes, len(c.router.reads)))
