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
RD = lambda a, n=4: int.from_bytes(bytes(cpu.mu.mem_read(a, n)), "little")
LO, HI = 0x40A0DD80, 0x40A0DDF0
ev=[]
def h(uc, access, address, size, value, user):
    ev.append((cpu.ins, "W" if access in (unicorn.UC_MEM_WRITE,) else "R", address, size, value, g("PC"), g("LR")))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE | unicorn.UC_HOOK_MEM_READ, h, begin=LO, end=HI)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("=== accesses to 0x%08X..0x%08X ===" % (LO, HI))
for e in ev[:80]:
    print("  ins=%-8d %s addr=%08X sz=%d val=%08X pc=%08X lr=%08X" % e)
print("total", len(ev))
print()
print("=== dump 0x40A0DD80..0x40A0DE00 (after) ===")
for a in range(LO, 0x40A0DE00, 4):
    print("  %08X = %08X" % (a, RD(a)))
