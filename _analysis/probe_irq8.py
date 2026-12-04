
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
tb = u32(0x02152224)
for i in (0x28, 0x29, 0x2A, 0x2B):
    e = tb + i*64
    body = [u32(e+j*4) for j in range(16)]
    print("idx 0x%02X (irq %d):" % (i, i-0x20))
    print("   " + " ".join("%08X" % (v or 0) for v in body))
