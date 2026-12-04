
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
def rdb(a):
    try: return int.from_bytes(c.mu.mem_read(a, 1), "little")
    except Exception: return None
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
for name, A in (("INIT", 0x409F8008), ("EMTsk", 0x409F80F8)):
    print("%-6s +0x3F=0x%02X +0x3C=0x%02X +0x3D=0x%02X +0x3E=0x%02X +0x80=0x%08X +0x3B=0x%02X" % (
        name, rdb(A+0x3F), rdb(A+0x3C), rdb(A+0x3D), rdb(A+0x3E), rd(A+0x80) or 0, rdb(A+0x3B)))
