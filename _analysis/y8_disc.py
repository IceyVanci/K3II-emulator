
import sys, time, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="discovery", with_devices=True)
c.timer_enable = True
t0 = time.time()
s = c.run(max_ins=20_000_000_000)
el = time.time() - t0
print("elapsed %.1fs ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d filled=%d" % (
    el, s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"], s["filled_pages"]))
uart = ""
for d in c.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text()
print("console:", repr(uart[:300]))
pages = collections.Counter()
for r in c.journal.records:
    if r.region == "UNMAPPED":
        pages[r.addr & ~0xFFF] += 1
print("unmapped pages touched:", len(pages))
for k, v in sorted(pages.items())[:12]:
    print("   0x%08X x%d" % (k, v))
print("   ... last:", [hex(k) for k in sorted(pages)[-6:]])
