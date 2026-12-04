
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 20000, 5, 160000
trace = []
armed = [False]
def hook(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    if addr == 0x02000044 and not armed[0]:
        armed[0] = True
        trace.append(("ENTER", addr, g("R3"), g("CPSR"), 0))
        return
    if armed[0] and len(trace) < 60:
        trace.append(("", addr, g("R3"), g("CPSR"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x02000044, end=0x02000044)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook)
st = cpu.run(max_ins=250000)
print("irq:", st["irq"])
for tag, addr, r3, cpsr, lr in trace[:40]:
    print("  %-5s pc=%08X r3=%08X cpsr=%08X mode=%02X lr=%08X"
          % (tag, addr, r3, cpsr, cpsr & 0x1F, lr))
