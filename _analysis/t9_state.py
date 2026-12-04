
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=40_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["timer_ticks"], s["irq"]["taken"],
    s["wfi"], s["console_chars"], s["journal"]))
print("per-cpu cur=0x%08X ready=0x%08X" % (rd(0x409F6820) or 0, rd(0x409F6824) or 0))
print("kernel time =", rd(0x403081E0))
print("INIT state +0x3B =", int.from_bytes(c.mu.mem_read(0x409F8043,1),"little"))
print("PC = 0x%08X" % c.mu.reg_read(15))
