
import sys, time
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
t0 = time.time()
s = c.run(max_ins=8_000_000_000)
el = time.time() - t0
print("elapsed %.1fs ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    el, s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"]))
r = c.journal.records[-1]
print("last: ins=%d pc=0x%08X %s addr=0x%08X size=%d value=0x%X %s %s" % (
    r.ins, r.pc, r.kind, r.addr, r.size, r.value, r.region, r.reason))
uart = ""
for d in c.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text()
print("console:", repr(uart[:200]))
