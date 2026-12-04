
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def h(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    ev.append((cpu.ins, addr, g("R0"), g("R1"), g("R4"), g("LR")))
for a in (0x02712828, 0x02300404, 0x026EFC64):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=a, end=a)
st = cpu.run(max_ins=760000)
print("ins", st["instructions"])
for e in ev[:40]:
    print("  ins=%-7d pc=%08X r0=%08X r1=%08X r4=%08X lr=%08X" % e)
print("total", len(ev))
