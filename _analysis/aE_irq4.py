
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def probe_irq(n, reach=20_000_000):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    st = c.run(max_ins=reach)
    c.max_ins = 10**15
    seen = []
    def on_code(uc, a, s, u): seen.append(a)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    cpsr = c.mu.reg_read(UC_ARM_REG_CPSR)
    c.mu.reg_write(UC_ARM_REG_CPSR, cpsr & ~0x80)
    ok = c.raise_irq(n)
    if not ok:
        return (n, "masked", [])
    try:
        c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC), 0, 0, 800)
    except Exception as e:
        return (n, "EXC " + type(e).__name__, [])
    core = [a for a in seen if a >= 0x02100000 and not (0x022EC000 <= a < 0x022ED000)]
    return (n, "ok %d instrs" % len(seen), collections.Counter(core).most_common(3))

for n in (5, 10, 11, 27, 29, 2):
    n_, status, top = probe_irq(n)
    print("irq %2d: %-18s %s" % (n_, status, [(hex(a), k) for a, k in top]))
