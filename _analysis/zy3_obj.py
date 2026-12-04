
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
la = 0x0213E98C + 0x668
print("literal at 0x%08X = 0x%08X" % (la, W(la)))
obj = W(la)
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("object at 0x%08X:" % obj)
for k in range(0, 0x40, 4):
    print("   +0x%02X = 0x%08X" % (k, rd(obj + k) or 0))
