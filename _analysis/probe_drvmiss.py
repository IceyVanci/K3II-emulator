
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 50000, 27, 3500000
ev = []
def h(uc, addr, size, user):
    g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
    ev.append((cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02125718, end=0x02125718)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02127DD4, end=0x02127DD4)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02125750, end=0x02125750)
st = cpu.run(max_ins=6000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for ins, pc, r0, r1, r2, lr in ev[:12]:
    print("  pc=%08X r0=%08X r1=%08X r2=%08X lr=%08X" % (pc, r0, r1, r2, lr))
