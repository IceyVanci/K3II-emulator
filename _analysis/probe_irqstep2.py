
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 50000, 27, 3500000
rec = []
state = {"n": 0}
def h(uc, addr, size, user):
    if 0x02151BAC <= addr <= 0x02151D28:
        state["n"] = 1
        rec.append((addr, uc.reg_read(A.UC_ARM_REG_SP), uc.reg_read(A.UC_ARM_REG_CPSR)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02151BAC, end=0x02151D28)
st = cpu.run(max_ins=6000000)
print("ins=%d stop=%s samples=%d" % (st["instructions"], st["stop_reason"], len(rec)))
prev = None
for pc, sp, cpsr in rec[:120]:
    mark = ""
    if prev is not None and sp != prev:
        mark = "  SP %+d" % (sp - prev)
    prev = sp
    print("  pc=%08X sp=%08X mode=%02X%s" % (pc, sp, cpsr & 0x1F, mark))
