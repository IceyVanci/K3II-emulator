
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
rec = []
def mk(tag):
    def h(uc, addr, size, user):
        if cpu.ins < 799000:
            return
        rec.append((tag, cpu.ins, uc.reg_read(A.UC_ARM_REG_CPSR),
                    uc.reg_read(A.UC_ARM_REG_SPSR), uc.reg_read(A.UC_ARM_REG_SP),
                    uc.reg_read(A.UC_ARM_REG_R12)))
    return h
for a, t in ((0x022EC2D8,"at-msr"), (0x022EC2DC,"at-ldm^")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=900000)
print("ins=%d taken=%d" % (st["instructions"], st["irq"]["taken"]))
for tag, ins, cpsr, spsr, sp, r12 in rec[:10]:
    print("  %-8s ins=%-7d cpsr=%08X(m%02X) spsr=%08X sp=%08X r12=%08X" % (
        tag, ins, cpsr, cpsr & 0x1F, spsr, sp, r12))
