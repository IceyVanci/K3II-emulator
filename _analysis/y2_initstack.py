
import sys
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
c.run(max_ins=30_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
A = 0x409F8008
sp = rd(A + 0x50)
print("INIT saved sp = 0x%08X" % (sp or 0))
print("frames:")
seen = 0
for k in range(0, 0x1200, 4):
    v = rd(sp + k)
    if v is None: break
    if (v - 4) in blset:
        t = blset[v - 4]
        print("   [sp+0x%04X] 0x%08X  <- call site 0x%08X targeting 0x%08X" % (k, v, v-4, t))
        seen += 1
        if seen > 25: break
print("frames found:", seen)
