
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=40000000)
txt = s["console"]
print("ins=%d stop=%s chars=%d" % (s["instructions"], s["stop_reason"], len(txt)))
lines = [l for l in txt.split("\r\n") if l]
print("lines:", len(lines))
cnt = collections.Counter(lines)
print("distinct lines:", len(cnt))
for l, n in cnt.most_common(12):
    print("   %-60s x%d" % (l[:60], n))
print()
print("first 15 lines:")
for l in lines[:15]:
    print("   ", l[:100])
