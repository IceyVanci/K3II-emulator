
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
for a in (0x02152214, 0x0215221C, 0x02152224, 0x02152230, 0x02152218, 0x02152220, 0x02152228):
    v = u32(a)
    print("  [%08X] = %s" % (a, "0x%08X"%v if v is not None else "unmapped"))
print()
tb = u32(0x02152224)
if tb:
    for i in range(0x20, 0x29):
        e = tb + i*64
        sp = u32(e+0x0C); nest = u32(e+0x1C)
        print("  irq %d: stack=0x%08X nest=0x%08X  first8=%s" % (
            i-0x20, sp or 0, nest or 0,
            " ".join("%08X"%(u32(e+j*4) or 0) for j in range(8))))
