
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
    g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
    if state["n"] == 0:
        if addr == 0x02000044:
            state["n"] = 1
            rec.append((addr, g("SP"), g("CPSR"), g("LR")))
        return
    if len(rec) < 400:
        rec.append((addr, g("SP"), g("CPSR"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=6000000)
print("ins=%d stop=%s entries=%d" % (st["instructions"], st["stop_reason"], len(rec)))
prev_sp = None
for pc, sp, cpsr, lr in rec:
    mark = ""
    if prev_sp is not None and sp != prev_sp:
        mark = "   SP %+d" % (sp - prev_sp)
    prev_sp = sp
    print("  pc=%08X sp=%08X mode=%02X lr=%08X%s" % (pc, sp, cpsr & 0x1F, lr, mark))
