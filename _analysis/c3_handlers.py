
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

BASE = 0x40308980

def w(uc, a):
    try:
        return int.from_bytes(uc.mem_read(a, 4), "little")
    except Exception:
        return None

for reach in (20_000_000, 1_140_000_000):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    c.run(max_ins=reach)
    mu = c.mu
    print("=== reach=%d  (ins=%d) ===" % (reach, c.ins))
    # table region
    print(" table 0x40308960..0x403089E0:")
    for a in range(0x40308960, 0x403089E0, 4):
        v = w(mu, a)
        print("   %08X: %s" % (a, ("%08X" % v) if v is not None else "----"))
    # records
    for i in range(3):
        rec = BASE + i*0x14
        f = [w(mu, rec+k) for k in range(0, 0x14, 4)]
        print(" rec%d @%08X: %s" % (i, rec, " ".join(("%08X"%x) if x is not None else "----" for x in f)))
        obj = f[2]
        if obj:
            o = [w(mu, obj+k) for k in range(0, 0x20, 4)]
            print("      obj %08X: %s" % (obj, " ".join(("%08X"%x) if x is not None else "----" for x in o)))
    print()
