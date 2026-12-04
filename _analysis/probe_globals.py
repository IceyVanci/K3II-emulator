
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
for a in (0x40308318, 0x4030831C, 0x40308320, 0x40308328, 0x40308118, 0x4030811C):
    print("  [0x%08X] = %s" % (a, "0x%08X"%u32(a) if u32(a) is not None else "unmapped"))
