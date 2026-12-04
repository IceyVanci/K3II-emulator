
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
log = c.router.log
for addr in (0xD0002020, 0xD0002054, 0xD0002120):
    ws = [(pc, v, s) for (pc, a, v, s) in log if a == addr]
    print("writes to 0x%08X in first %d logged writes: %d" % (addr, len(log), len(ws)))
    for x in ws[:5]:
        print("    pc=0x%08X val=0x%08X size=%d" % x)
print()
print("log capacity note: router.log_limit =", c.router.log_limit, " entries:", len(log))
