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
intr=[]
def hi(uc, intno, user):
    intr.append((cpu.ins, intno, g("PC"), g("CPSR")))
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, hi)
icd=[]
def hr(uc, access, address, size, value, user):
    icd.append((cpu.ins, address, size, value, g("PC")))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, hr, begin=0xF8100100, end=0xF8100120)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s console=%r" % (st["instructions"], st["stop_reason"], st["console"][:120]))
print()
print("=== UC_HOOK_INTR (ins, intno, pc, cpsr) ===")
for e in intr:
    print("  ins=%-8d intno=%d pc=%08X cpsr=%08X" % e)
print()
print("=== reads in 0xF8100100..0xF8100120 (ins, addr, size, val, pc) ===")
for e in icd:
    print("  ins=%-8d addr=%08X sz=%d val=%08X pc=%08X" % e)
