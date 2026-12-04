
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=20000000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
base = 0x409F3008
nz = []
for n in range(161):
    a = base + n * 0x40
    h = rd(a + 0xC); t = rd(a + 0x10); s8 = rd(a + 0x8)
    if h or t or s8:
        nz.append((n, rd(a), rd(a+4), s8, h, t))
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))
print("records with anything set:")
for n, f0, f4, f8, h, t in nz:
    print("   irq %-3d rec=0x%08X +0=%08X +4=0x%08X +8=0x%08X +0xC=0x%08X +0x10=0x%08X" % (
        n, base + n*0x40, f0, f4, f8, h, t))
print("count:", len(nz))
