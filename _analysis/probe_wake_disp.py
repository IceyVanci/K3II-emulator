
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
ev = []
def h_entry(uc, addr, size, user):
    g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
    ev.append(("IRQ-ENTRY", addr, g("CPSR"), g("LR")))
def h_disp(uc, addr, size, user):
    g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
    ev.append(("DISPATCH", addr, g("CPSR"), g("LR"), g("IP")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_entry, begin=0x02000044, end=0x02000044)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_disp, begin=0x022EC2B4, end=0x022EC2B4)
st = cpu.run(max_ins=2500000)
print("ins=%d stop=%s taken=%d" % (st["instructions"], st["stop_reason"], st["irq"]["taken"]))
for e in ev[:12]:
    print("  ", e[0], "pc=%08X cpsr=%08X" % (e[1], e[2]), "lr=%08X" % e[3], ("ip=%08X"%e[4]) if len(e)>4 else "")
