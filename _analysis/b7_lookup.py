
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
    uc.reg_write(UC_ARM_REG_PC, 0x02127DD4)
    try:
        uc.emu_start(0x02127DD4, 0, 0, 200)
    except Exception as e:
        return None
    return uc.reg_read(UC_ARM_REG_R0)

seen = {}
for n in range(0, 64):
    o = lookup(n)
    seen.setdefault(o, []).append(n)
print("对象 -> 覆盖的 IRQ 列表")
for o, lst in sorted(seen.items(), key=lambda kv: (kv[0] or 0)):
    print("   0x%08X  %s" % (o or 0, lst))
