
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
s = c.run(max_ins=4000000)
print("BASELINE ins=%d stop=%s console=%d writes=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["console_chars"], s["device_writes"], s["journal"]))
c2 = Cpu(img, mode="strict", with_devices=True)
c2.timer_enable = True
s2 = c2.run(max_ins=30_000_000)
uart = ""
for d in c2.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text()
lines = [l for l in uart.split("\r\n") if l]
cnt = collections.Counter(lines)
print("TIMER ins=%d stop=%s chars=%d lines=%d" % (s2["instructions"], s2["stop_reason"], len(uart), len(lines)))
for l, n in cnt.most_common(10):
    print("   %-68s x%d" % (l[:68], n))
print("first 12:")
for l in lines[:12]:
    print("   ", l[:110])
