
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
for lim in (1_130_000_000, 1_200_000_000):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    s = c.run(max_ins=lim)
    print("limit=%d ins=%d  GPIO 0xD0002020 reads=%d  total reads=%d" % (
        lim, s["instructions"], c.router.reads.get(0xD0002020, 0), sum(c.router.reads.values())))
