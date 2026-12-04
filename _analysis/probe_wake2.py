
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
orig = cpu.raise_irq
log = []
def patched(n=0):
    before = cpu.mu.reg_read(13)  # not used
    import unicorn.arm_const as A
    pc0 = cpu.mu.reg_read(A.UC_ARM_REG_PC)
    ok = orig(n)
    pc1 = cpu.mu.reg_read(A.UC_ARM_REG_PC)
    cpsr = cpu.mu.reg_read(A.UC_ARM_REG_CPSR)
    log.append((cpu.ins, pc0, ok, pc1, cpsr))
    return ok
cpu.raise_irq = patched
st = cpu.run(max_ins=2500000)
print("ins=%d stop=%s taken=%d" % (st["instructions"], st["stop_reason"], st["irq"]["taken"]))
for e in log[:5]:
    print("  ins=%d pc0=%08X ok=%s pc1=%08X cpsr=%08X" % e)
print("0x02000044 in tail?", 0x02000044 in cpu.tail_pc)
print("tail sample:", ["0x%08X"%p for p in list(cpu.tail_pc)[-12:]])
