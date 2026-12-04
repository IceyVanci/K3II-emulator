
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def mk(tag):
    def h(uc, addr, size, user):
        g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
        ev.append((tag, cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("LR"), g("SP")))
    return h
for a, t in ((0x0256B480, "B480"), (0x0252C4D8, "C4D8")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=760000)
print("ins", st["instructions"], st["stop_reason"])
for e in ev[:12]:
    print("  %-5s ins=%-7d pc=%08X r0=%08X r1=%08X r2=%08X lr=%08X sp=%08X" % e)
print("total", len(ev))
