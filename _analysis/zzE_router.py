
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
rd = c.router.reads
print("router.reads entries:", len(rd), "total:", sum(rd.values()))
top = [(a, n) for a, n in rd.most_common(400) if 0xD0000000 <= a < 0xD0003000]
print("GPIO/pinmux reads (from router counter):", len(top), "total", sum(n for _, n in top))
for a, n in top[:10]:
    print("   0x%08X x%d" % (a, n))
