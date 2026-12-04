
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number = 5000, 5
log = []
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    log.append((cpu.ins, addr, g("IP"), g("LR"), g("CPSR")))
for a in (0x022EC2B4, 0x022EC2F4, 0x02000044, 0x02000060):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
st = cpu.run(max_ins=800000)
print("irq:", st["irq"])
for t in log[:14]:
    print("  ins=%d pc=%08X ip=%08X lr=%08X cpsr=%08X" % t)
print("...total", len(log))
