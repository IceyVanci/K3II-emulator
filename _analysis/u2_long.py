
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=55_000_000)
A = 0x409F8008
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("ins=%d console=%d wfi=%d ticks=%d taken=%d time=%d distinct_pc=%d" % (
    s["instructions"], s["console_chars"], s["wfi"], s["timer_ticks"],
    s["irq"]["taken"], rd(0x403081E0) or 0, len(ex)))
print("INIT state +0x3B =", int.from_bytes(c.mu.mem_read(A+0x3B,1),"little"),
      " +0x70 =", rd(A+0x70), " node=0x%08X" % (rd(A+0x68) or 0))
print("per-cpu cur=0x%08X ready=0x%08X" % (rd(0x409F6820) or 0, rd(0x409F6824) or 0))
