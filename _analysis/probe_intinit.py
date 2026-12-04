
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
ev = []
def h(uc, access, address, size, value, user):
    if 0x02152210 <= address < 0x02152240:
        ev.append((cpu.ins, uc.reg_read(A.UC_ARM_REG_PC), address, value))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s writes=%d" % (st["instructions"], st["stop_reason"], len(ev)))
for e in ev[:20]:
    print("  ins=%-7d pc=%08X addr=%08X val=%08X" % e)
