
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
orig = cpu.raise_irq
ev = []
def patched(n=0):
    pc = cpu.mu.reg_read(A.UC_ARM_REG_PC)
    cpsr = cpu.mu.reg_read(A.UC_ARM_REG_CPSR)
    ok = orig(n)
    ev.append((cpu.ins, pc, cpsr, ok))
    return ok
cpu.raise_irq = patched
st = cpu.run(max_ins=2000000)
print("ins=%d ticks=%d taken=%d" % (st["instructions"], st["timer_ticks"], st["irq"]["taken"]))
for ins, pc, cpsr, ok in ev[:5]:
    print("  raise at ins=%-8d pc=%08X cpsr=%08X mode=%02X I=%d ok=%s" % (ins, pc, cpsr, cpsr & 0x1F, (cpsr>>7)&1, ok))
