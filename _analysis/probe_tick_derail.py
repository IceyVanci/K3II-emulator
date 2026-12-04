
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
seq = []
def h(uc, addr, size, user):
    if 295200 <= cpu.ins <= 295400:
        seq.append((cpu.ins, addr, uc.reg_read(A.UC_ARM_REG_CPSR), uc.reg_read(A.UC_ARM_REG_LR)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=400000)
print("ins=%d stop=%s ticks=%d taken=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"], st["console_chars"]))
print("captured:", len(seq))
uniq = []
seen = set()
for ins, a, c, lr in seq:
    if a not in seen:
        seen.add(a); uniq.append((ins, a, c & 0x1F))
print("unique PCs in window:", ["%08X(m%d)"%(a,m) for _,a,m in uniq[:40]])
