
import sys, time
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
t0 = time.time()
s = c.run(max_ins=4_500_000_000)
el = time.time() - t0
print("elapsed %.1fs ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    el, s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"]))
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
A = 0x409F8008
print("INIT state=0x%02X  cur=0x%08X ready=0x%08X  time=%d" % (
    int.from_bytes(c.mu.mem_read(A+0x3B,1),"little"), rd(0x409F6820) or 0,
    rd(0x409F6824) or 0, rd(0x403081E0) or 0))
r = c.journal.records[-1]
print("last journal: ins=%d pc=0x%08X %s addr=0x%08X %s" % (r.ins, r.pc, r.kind, r.addr, r.region))
print("tail_pc last 30:", [hex(x) for x in list(c.tail_pc)[-30:]])
