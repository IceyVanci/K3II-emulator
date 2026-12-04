
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=20_000_000)
mu = c.mu
def w(a):
    try: return int.from_bytes(mu.mem_read(a,4),"little")
    except Exception: return None
def dump(lo, hi, label):
    print("--- %s %08X..%08X ---" % (label, lo, hi))
    for a in range(lo, hi, 4):
        v = w(a)
        print("  %08X: %s" % (a, ("%08X"%v) if v is not None else "--------"))
dump(0x40308000, 0x40308100, "range-structs")
dump(0x40308840, 0x40308990, "prefix")
