
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period = 20000; cpu.irq_number = 5
ev = collections.Counter()
def h(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    if addr == 0x02000050:
        ev[("entry", g("R3"))] += 1
    elif addr == 0x02000060:
        ev[("after-spurious-check", g("R3"))] += 1
    elif addr == 0x022EC2B4:
        ev[("dispatch", g("IP"))] += 1
for a in (0x02000050, 0x02000060, 0x022EC2B4):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=a, end=a)
st = cpu.run(entry=0x02000200, max_ins=800000)
print("ins", st["instructions"], "irq", st["irq"])
for k, v in ev.most_common(20):
    print("  %s %s = %d" % (k[0], ("0x%08X" % k[1]) if isinstance(k[1], int) else k[1], v))
