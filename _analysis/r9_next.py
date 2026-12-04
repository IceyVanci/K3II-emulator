
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=40000000)
print("ins=%d stop=%s ticks=%d taken=%d console=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["console_chars"], s["journal"]))
print("console:", repr(s["console"][:300]))
r = c.journal.records[-1]
print("last: pc=0x%08X %s addr=0x%08X size=%d %s %s" % (r.pc, r.kind, r.addr, r.size, r.region, r.reason))
