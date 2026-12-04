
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
        sp = uc.reg_read(A.UC_ARM_REG_SP)
        try:
            top = int.from_bytes(bytes(uc.mem_read(sp, 4)), "little")
        except Exception:
            top = -1
        rec.append((tag, cpu.ins, sp, top, uc.reg_read(A.UC_ARM_REG_CPSR) & 0x1F))
    return h
for a, t in ((0x02000044,"IRQ-entry"), (0x022EC2D0,"pop1"), (0x022EC2D4,"pop2"),
             (0x022EC2D8,"msr"), (0x022EC2DC,"pop345")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=1400000)
print("ins=%d taken=%d" % (st["instructions"], st["irq"]["taken"]))
for tag, ins, sp, top, m in rec[:16]:
    print("  %-10s ins=%-8d sp=%08X [sp]=%08X mode=%02X" % (tag, ins, sp, top & 0xFFFFFFFF, m))
