
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
trans = []
last = [None]
def h(uc, addr, size, user):
    if cpu.ins < 790000:
        return
    i = (uc.reg_read(A.UC_ARM_REG_CPSR) >> 7) & 1
    if last[0] is None:
        last[0] = i; trans.append((cpu.ins, i))
    elif i != last[0]:
        last[0] = i; trans.append((cpu.ins, i))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=2000000)
print("ins=%d stop=%s ticks=%d taken=%d" % (st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"]))
print("I-bit transitions after 790k:", len(trans))
for t in trans[:16]:
    print("   ins=%-8d I=%d" % t)
print("...")
for t in trans[-6:]:
    print("   ins=%-8d I=%d" % t)
