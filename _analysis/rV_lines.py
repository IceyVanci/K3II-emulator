
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

for label, n in (("4M", 4_000_000), ("20M", 20_000_000), ("40M", 40_000_000)):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    s = c.run(max_ins=n)
    clk = None
    for d in c.router.devices:
        if d.base == 0xF8100000:
            clk = d; break
    bits = [i for i in range(32) if (clk.irq_enable_bits >> i) & 1]
    print("%-4s ins=%-9d console=%-5d enabled lines: %s" % (label, s["instructions"], s["console_chars"], bits))
