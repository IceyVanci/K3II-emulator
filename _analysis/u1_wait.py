
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=40_000_000)
A = 0x409F8008
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("ins=%d console=%d wfi=%d time=%d" % (s["instructions"], s["console_chars"], s["wfi"], rd(0x403081E0)))
print("INIT TCB:")
for off in (0x00, 0x04, 0x08, 0x0C, 0x68, 0x6C, 0x70, 0x78, 0x7C):
    print("   +0x%02X = 0x%08X" % (off, rd(A + off) or 0))
nxt = rd(A + 0x68) or 0
print("list head at 0x%08X : next=0x%08X prev=0x%08X" % (nxt, rd(nxt) or 0, rd(nxt+4) or 0))
