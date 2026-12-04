
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
# 记录被中断那一刻的 PC 与 CPSR.I
ev = []
def intr(uc, intno, user):
    if intno == 5 and len(ev) < 4:
        ev.append((cpu.ins, uc.reg_read(A.UC_ARM_REG_PC), uc.reg_read(A.UC_ARM_REG_CPSR)))
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, intr)
st = cpu.run(max_ins=2000000)
print("ins=%d ticks=%d taken=%d" % (st["instructions"], st["timer_ticks"], st["irq"]["taken"]))
for ins, pc, cpsr in ev:
    print("  IRQ at ins=%d pc=%08X cpsr=%08X mode=%02X I=%d" % (ins, pc, cpsr, cpsr & 0x1F, (cpsr>>7)&1))
