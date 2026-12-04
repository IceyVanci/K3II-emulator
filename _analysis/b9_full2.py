
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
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
print("at 1.14e9: object -> IRQ range")
for o, lst in sorted(seen.items(), key=lambda kv: (kv[0] or 0)):
    print("   obj=0x%08X  n=%-3d  range %d..%d" % (o or 0, len(lst), lst[0], lst[-1]))
# 再读三个对象的内容
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a,4),"little")
    except Exception: return None
for base in (0x40308988, 0x4030899C, 0x403089B0, 0x403089D4):
    f = [rd(base+k) or 0 for k in range(0, 0x18, 4)]
    print("   [0x%08X] %s" % (base, " ".join("%08X" % x for x in f)))
