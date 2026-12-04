
import sys, time
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=8_000_000_000)
print("ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"]))
r = c.journal.records[-1]
print("last journal: ins=%d pc=0x%08X %s addr=0x%08X size=%d value=0x%X region=%s reason=%s" % (
    r.ins, r.pc, r.kind, r.addr, r.size, r.value, r.region, r.reason))
