
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=20_000_000)
uart = ""
for d in c.router.devices:
    if hasattr(d, "get_text"):
        uart = d.get_text()
lines = [l for l in uart.split("\r\n") if l]
cnt = collections.Counter(lines)
print("console chars:", len(uart), "lines:", len(lines), "distinct:", len(cnt))
for l, n in cnt.most_common(10):
    print("   %-70s x%d" % (l[:70], n))
