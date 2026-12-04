
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=30_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
base = 0x409F3008
nz = []
for n in range(161):
    a = base + n * 0x40
    vals = [rd(a + k*4) or 0 for k in range(8)]
    if any(vals):
        nz.append((n, vals))
print("ins=%d console=%d records populated: %d" % (s["instructions"], s["console_chars"], len(nz)))
for n, vals in nz:
    print("   irq %-3d rec=0x%08X  %s" % (n, base + n*0x40, " ".join("%08X" % v for v in vals)))
