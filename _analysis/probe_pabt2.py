
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
tail = collections.deque(maxlen=60)
stop = {"hit": False}
def h(uc, addr, size, user):
    if not stop["hit"]:
        tail.append((addr, uc.reg_read(A.UC_ARM_REG_CPSR) & 0x1F, uc.reg_read(A.UC_ARM_REG_LR)))
def intr(uc, intno, user):
    if intno == 3 and not stop["hit"]:
        stop["hit"] = True
        uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, intr)
st = cpu.run(max_ins=8000000)
print("ins=%d stop=%s pabt=%s ticks=%d taken=%d" % (st["instructions"], st["stop_reason"], stop["hit"], st["timer_ticks"], st["irq"]["taken"]))
rows = list(tail)
for a, m, lr in rows[-34:]:
    print("  pc=%08X mode=%02X lr=%08X" % (a, m, lr))
