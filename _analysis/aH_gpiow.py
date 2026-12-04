
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
log = c.router.log
print("router.log entries:", len(log))
w = [(pc, a, v, s) for (pc, a, v, s) in log if 0xD0002000 <= a < 0xD0003000]
print("writes into GPIO block:", len(w))
for x in w[:20]:
    print("   pc=0x%08X addr=0x%08X val=0x%08X size=%d" % x)
r = c.router.reads
print()
print("0xD0002020 reads:", r.get(0xD0002020, 0))
print("0xD0002054 reads:", r.get(0xD0002054, 0))
