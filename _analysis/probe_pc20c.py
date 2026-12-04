
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
rec = []
n = [0]
def h(uc, addr, size, user):
    g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
    cpsr = g("CPSR")
    if n[0] == 0 and (cpsr & 0x1F) == 0x12:
        n[0] = 1
    if n[0] and len(rec) < 60:
        rec.append((addr, cpsr, g("LR"), g("IP"), g("R0"), g("R3")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=2500000)
print("ins=%d stop=%s taken=%d" % (st["instructions"], st["stop_reason"], st["irq"]["taken"]))
for addr, cpsr, lr, ip, r0, r3 in rec:
    print("  pc=%08X cpsr=%08X mode=%02X lr=%08X ip=%08X r0=%08X r3=%08X"
          % (addr, cpsr, cpsr & 0x1F, lr, ip, r0, r3))
