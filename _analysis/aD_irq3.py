
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
st = c.run(max_ins=1_140_000_000)
c.max_ins = 10**15
print("reached ins=%d" % st["instructions"])
seen = []
def on_code(uc, a, s, u):
    seen.append(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
rows = []
for n in range(0, 32):
    cpsr = c.mu.reg_read(UC_ARM_REG_CPSR)
    c.mu.reg_write(UC_ARM_REG_CPSR, cpsr & ~0x80)
    seen.clear()
    ok = c.raise_irq(n)
    if not ok:
        continue
    try:
        c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC), 0, 0, 600)
    except Exception as e:
        rows.append((n, "EXC " + type(e).__name__))
        continue
    core = [a for a in seen if a >= 0x02100000 and not (0x022EC000 <= a < 0x022ED000)]
    top = collections.Counter(core).most_common(2)
    rows.append((n, "%d instrs, handlers: %s" % (len(seen), [(hex(a), k) for a, k in top])))
for n, r in rows:
    print("  %2d  %s" % (n, r))
