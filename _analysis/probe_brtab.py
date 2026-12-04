
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
TBL = 0x022F3524
def target(addr):
    w = u32(addr)
    if w is None or (w >> 24) != 0xEA:
        return None
    off = w & 0xFFFFFF
    if off & 0x800000: off -= 0x1000000
    return (addr + 8 + off*4) & 0xFFFFFFFF
base_target = target(TBL)
print("default target:", "0x%08X" % base_target)
seen = {}
for n in range(0, 0x400):
    t = target(TBL + n*4)
    seen.setdefault(t, []).append(n)
print("distinct targets:", len(seen))
for t, ns in sorted(seen.items(), key=lambda kv: -len(kv[1]))[:10]:
    print("   target %s  count=%d  first indices=%s" % (
        "0x%08X"%t if t else "None", len(ns), ns[:10]))
