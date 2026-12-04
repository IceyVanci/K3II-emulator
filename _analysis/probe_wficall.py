
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
ev = []
def mk(tag):
    def h(uc, addr, size, user):
        ev.append((tag, cpu.ins, addr, uc.reg_read(A.UC_ARM_REG_LR)))
    return h
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk("WFI"), begin=0x022EC460, end=0x022EC460)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk("WFI2"), begin=0x02151A2C, end=0x02151A2C)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for e in ev[:10]:
    print("  %s ins=%d pc=%08X lr=%08X" % e)
print("total", len(ev))
