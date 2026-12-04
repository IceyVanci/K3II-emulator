
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
ev = []
def mk(tag):
    def h(uc, addr, size, user):
        if len(ev) < 20:
            g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
            ev.append((tag, cpu.ins, g("R0"), g("R1"), g("LR")))
    return h
for a, t in ((0x025CD64C,"default-irq"), (0x02125718,"drv-dispatch"), (0x02127DD4,"lookup")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=1000000)
print("ins=%d stop=%s ticks=%d taken=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"], st["console_chars"]))
for e in ev:
    print("  %-12s ins=%-7d r0=%08X r1=%08X lr=%08X" % e)
