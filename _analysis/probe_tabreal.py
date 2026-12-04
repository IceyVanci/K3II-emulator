
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
print("=== 0x022F3520 .. 0x022F3560 (image) ===")
for a in range(0x022F3520, 0x022F3560, 4):
    print("  %08X = %08X" % (a, u32(a) or 0))
print()
print("=== per-irq pointer +0x04 and what it points at ===")
base = u32(0x40308118)
for irq in range(0, 8):
    e = base + (0x20+irq)*64
    p = u32(e+4)
    tgt = u32(p) if p else None
    print("  irq %d: rec=0x%08X ptr=0x%08X -> *ptr=0x%08X" % (irq, e, p or 0, tgt or 0))
