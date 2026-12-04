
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
    log.append((addr, g("CPSR"), g("LR"), g("PC")))
for a in (0x02000044, 0x022EC2B4, 0x022EC2F4):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
st = cpu.run(max_ins=30000)
print("irq:", st["irq"], "exc:", st["exceptions"]["counts"])
for a, cpsr, lr, pc in log[:12]:
    print("  pc=%08X cpsr=%08X mode=%02X I=%d lr=%08X" % (a, cpsr, cpsr & 0x1F, (cpsr>>7)&1, lr))
print("final cpsr=%08X mode=%02X" % (cpu.mu.reg_read(A.UC_ARM_REG_CPSR), cpu.mu.reg_read(A.UC_ARM_REG_CPSR)&0x1F))
