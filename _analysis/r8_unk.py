
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=30000000)
print("ins=%d stop=%s journal=%d" % (s["instructions"], s["stop_reason"], s["journal"]))
r = c.journal.records[-1]
print("pc=0x%08X %s addr=0x%08X size=%d value=0x%X region=%s reason=%s" % (
    r.pc, r.kind, r.addr, r.size, r.value, r.region, r.reason))
# 前面几条也看看
for x in c.journal.records[-4:-1]:
    print("   prev: pc=0x%08X %s addr=0x%08X size=%d %s %s" % (x.pc, x.kind, x.addr, x.size, x.region, x.reason))
