
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def probe_obj(n, reach):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    c.run(max_ins=reach)
    c.max_ins = 10**15
    got = {}
    def on_code(uc, a, s, u):
        if a == 0x02125724 and "obj" not in got:
            got["obj"] = uc.reg_read(UC_ARM_REG_R0)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(n)
    try:
        c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC), 0, 0, 2000)
    except Exception:
        pass
    return got.get("obj")

for reach in (20_000_000, 1_140_000_000):
    for n in (16, 20, 26):
        o = probe_obj(n, reach)
        print("reach=%-12d irq %2d -> obj %s" % (reach, n, ("0x%08X" % o) if o else "未捕获"))
