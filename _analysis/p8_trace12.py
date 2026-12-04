import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
ev=[]
def h(uc, access, address, size, value, user):
    ev.append((cpu.ins, address, size, value, g("PC"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h, begin=0x40A0DDA4, end=0x40A0DDC0)
intr=[]
def hi(uc, intno, user):
    intr.append((cpu.ins, intno, g("PC"), g("CPSR"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, hi)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("=== UC_HOOK_INTR events (ins, intno, pc, cpsr, lr) ===")
for e in intr:
    print("  ins=%-8d intno=%d pc=%08X cpsr=%08X lr=%08X" % e)
print()
print("=== writes to 0x40A0DDA4..0x40A0DDC0 : (ins, addr, size, val, pc, lr) ===")
for e in ev:
    print("  ins=%-8d addr=%08X sz=%d val=%08X pc=%08X lr=%08X" % e)
print("total", len(ev))
