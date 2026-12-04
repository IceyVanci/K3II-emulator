
import sys, time
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
blset = {}
for o in range(0, N - 4, 4):
    w = int.from_bytes(img[o:o+4], "little")
    op = w & 0x0F000000
    if op not in (0x0B000000, 0x0A000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000: d -= 0x1000000
    a = BASE + o
    blset[a] = ((a + 8) + d*4) & 0xFFFFFFFF
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_200_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
B = 0x409F80F8
print("EMTsk TCB:")
for off in (0x00,0x04,0x08,0x0C,0x10,0x14,0x18,0x1C,0x20,0x3B,0x3C,0x40,0x44,0x48,0x50,0x68,0x6C,0x88,0x9C,0xC8):
    print("   +0x%02X = 0x%08X" % (off, rd(B+off) or 0))
sp = rd(B + 0x50)
print("EMTsk sp=0x%08X  unwind:" % (sp or 0))
if sp:
    n = 0
    for k in range(0, 0x1000, 4):
        v = rd(sp + k)
        if v is None: break
        if (v - 4) in blset:
            print("   [sp+0x%04X] ret 0x%08X <- 0x%08X -> 0x%08X" % (k, v, v-4, blset[v-4]))
            n += 1
            if n > 16: break
    print("frames:", n)
