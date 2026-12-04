
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return -1

LO, HI = 0x40B1C000, 0x40B22000
found = []
for a in range(LO, HI, 4):
    v = rd(a)
    if 0xD0001000 <= v < 0xD0003000:
        mask = rd(a + 0x10)
        obj = a - 0x14
        found.append((obj, v, mask))
print("GPIO descriptor candidates in %08X..%08X: %d" % (LO, HI, len(found)))
seen = set()
for obj, v, mask in found:
    key = (v, mask)
    if key in seen:
        continue
    seen.add(key)
    print("   obj=0x%08X  reg=0x%08X  mask=0x%08X" % (obj, v, mask))
