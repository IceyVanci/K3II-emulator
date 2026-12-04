
import sys, time
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

t0=time.time(); c=Cpu(img,mode="strict",with_devices=True); t1=time.time()
print("Cpu() construct: %.3f s" % (t1-t0))

c.timer_enable=True
t0=time.time(); c.run(max_ins=3_539_094); t1=time.time()
print("strict baseline run (no hook): %.3f s  ins=%d stop=%s" % (t1-t0, c.ins, c._stop_reason))
base_ins=c.ins

# now with a write hook
PAGE=0x1000
dirty=set()
def onw(uc, access, address, size, value, user):
    dirty.add(address >> 12)
c2=Cpu(img,mode="strict",with_devices=True)
c2.timer_enable=True
c2.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, onw)
t0=time.time(); c2.run(max_ins=3_539_094); t1=time.time()
print("strict baseline run (write hook): %.3f s  ins=%d dirty_pages=%d" % (t1-t0, c2.ins, len(dirty)))
t0=time.time()
blob = b"".join(bytes(c2.mu.mem_read(p<<12, PAGE)) for p in sorted(dirty))
t1=time.time()
print("capture %d pages = %.2f MB in %.3f s" % (len(dirty), len(blob)/1048576, t1-t0))
t0=time.time()
for i,p in enumerate(sorted(dirty)):
    pass
print("dummy loop %.3f s" % (time.time()-t0))
