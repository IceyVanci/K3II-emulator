
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 50000, 10, 3500000
tail = collections.deque(maxlen=80)
stop = {"hit": False}
def h(uc, addr, size, user):
    if not stop["hit"]:
        tail.append((addr, uc.reg_read(A.UC_ARM_REG_CPSR), uc.reg_read(A.UC_ARM_REG_LR)))
def intr(uc, intno, user):
    if intno == 3 and not stop["hit"]:
        stop["hit"] = True
        uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, intr)
st = cpu.run(max_ins=6000000)
print("ins=%d stop=%s pabt_hit=%s" % (st["instructions"], st["stop_reason"], stop["hit"]))
rows = list(tail)
for addr, cpsr, lr in rows[-40:]:
    print("  pc=%08X cpsr=%08X mode=%02X lr=%08X" % (addr, cpsr, cpsr & 0x1F, lr))
