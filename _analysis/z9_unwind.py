
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
blset = {}
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    op = w & 0x0F000000
    if op not in (0x0B000000, 0x0A000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000: d -= 0x1000000
    a = BASE + off
    blset[a] = ((a + 8) + d*4) & 0xFFFFFFFF

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
t0 = time.time()
s = c.run(max_ins=1_600_000_000)
print("elapsed %.1fs ins=%d stop=%s ticks=%d wfi=%d console=%d" % (
    time.time()-t0, s["instructions"], s["stop_reason"], s["timer_ticks"], s["wfi"], s["console_chars"]))
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
A = 0x409F8008
sp = rd(A + 0x50)
print("INIT state=0x%02X sp=0x%08X" % (
    int.from_bytes(c.mu.mem_read(A+0x3B,1),"little"), sp or 0))
print("frames:")
n = 0
for k in range(0, 0x1200, 4):
    v = rd(sp + k)
    if v is None: break
    if (v - 4) in blset:
        print("   [sp+0x%04X] ret 0x%08X  <- 0x%08X -> 0x%08X" % (k, v, v-4, blset[v-4]))
        n += 1
        if n > 20: break
