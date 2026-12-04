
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
s2 = c2.run(max_ins=40000000)
txt = s2["console"]
lines = [l for l in txt.split("\r\n") if l]
cnt = collections.Counter(lines)
print("TIMER ins=%d stop=%s chars=%d lines=%d journal=%d" % (
    s2["instructions"], s2["stop_reason"], len(txt), len(lines), s2["journal"]))
for l, n in cnt.most_common(8):
    print("   %-64s x%d" % (l[:64], n))
print("first 10:")
for l in lines[:10]:
    print("   ", l[:110])
