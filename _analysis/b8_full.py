
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=20_000_000)
c.max_ins = 10**15
def lookup(n):
    uc = c.mu
    uc.reg_write(UC_ARM_REG_R0, n)
    try:
        uc.emu_start(0x02127DD4, 0, 0, 200)
    except Exception:
        return None
    return uc.reg_read(UC_ARM_REG_R0)
seen = {}
for n in range(0, 256):
    o = lookup(n)
    seen.setdefault(o, []).append(n)
for o, lst in sorted(seen.items(), key=lambda kv: (kv[0] or 0)):
    lo, hi = lst[0], lst[-1]
    print("   obj=0x%08X  n=%-3d  range %d..%d  %s" % (o or 0, len(lst), lo, hi,
          "齐全" if len(lst) == hi-lo+1 else "不连续"))
