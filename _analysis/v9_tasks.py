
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
def st(a):
    return int.from_bytes(c.mu.mem_read(a + 0x3B, 1), "little")
print("ins=%d console=%d time=%d" % (s["instructions"], s["console_chars"], rd(0x403081E0) or 0))
for name, a in (("INIT", 0x409F8008), ("EMTsk", 0x409F80F8)):
    print("%-6s state=0x%02X  +0x08=0x%08X +0x0C=0x%08X +0x68=0x%08X +0x70=0x%08X +0x50=0x%08X" % (
        name, st(a), rd(a+0x08) or 0, rd(a+0x0C) or 0, rd(a+0x68) or 0,
        rd(a+0x70) or 0, rd(a+0x50) or 0))
print("per-cpu cur=0x%08X ready=0x%08X" % (rd(0x409F6820) or 0, rd(0x409F6824) or 0))
