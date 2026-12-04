
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
rec = []
def h(uc, addr, size, user):
    if 0x02151BAC <= addr <= 0x02151D28:
        rec.append((addr, uc.reg_read(A.UC_ARM_REG_SP), uc.reg_read(A.UC_ARM_REG_CPSR) & 0x1F))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02151BAC, end=0x02151D28)
st = cpu.run(max_ins=1000000)
print("ins=%d taken=%d samples=%d" % (st["instructions"], st["irq"]["taken"], len(rec)))
prev = None
for addr, sp, m in rec[:80]:
    mark = ""
    if prev is not None and sp != prev:
        mark = "  SP %+d" % (sp - prev)
    prev = sp
    print("  pc=%08X sp=%08X mode=%02X%s" % (addr, sp, m, mark))
