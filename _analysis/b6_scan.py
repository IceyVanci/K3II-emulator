
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
hits = []
for a in range(0x40308800, 0x40309000, 4):
    v = rd(a)
    if v and 0x02000000 <= v < 0x03010000:
        hits.append((a, v))
print("code pointers found in 0x40308800..0x40309000: %d" % len(hits))
for a, v in hits:
    print("   [0x%08X] = 0x%08X" % (a, v))
