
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
        if len(ev) < 30:
            g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
            ev.append((tag, cpu.ins, addr, g("R0"), g("R3"), g("IP")))
    return h
for a, t in ((0x02000044,"ENTRY"), (0x022EC2B4,"DISPATCH"), (0x02125718,"DRV"), (0x022EC2F4,"PANIC")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=1200000)
print("ins=%d stop=%s ticks=%d taken=%d" % (st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"]))
print("console:", repr(st["console"][:80]))
for e in ev[:25]:
    print("  %-8s ins=%-7d pc=%08X r0=%08X r3=%08X ip=%08X" % e)
