
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
base = u32(0x40308118)
print("real table base = [0x40308118] = 0x%08X" % (base or 0))
for irq in range(0, 10):
    e = base + (0x20+irq)*64
    w = [u32(e+j*4) for j in range(10)]
    dev = [("%08X"%v) for v in w if v and (0x30000000 <= v < 0x31000000 or 0xC0000000 <= v < 0xD0000000 or 0x20000000 <= v < 0x21000000)]
    print("  irq %-2d @0x%08X: %s  dev=%s" % (irq, e, " ".join("%08X"%(v or 0) for v in w), dev))
