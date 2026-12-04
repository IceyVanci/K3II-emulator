
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def h(uc, addr, size, user):
    if len(ev) < 6:
        g = lambda k: uc.reg_read(getattr(A, "UC_ARM_REG_"+k))
        ev.append((cpu.ins, addr, g("LR"), g("R0"), g("SP")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02707380, end=0x02707380)
st = cpu.run(max_ins=800000)
print("ins=%d stop=%s console=%r" % (st["instructions"], st["stop_reason"], st["console"]))
for e in ev:
    print("   ins=%d pc=%08X lr=%08X r0=%08X sp=%08X" % e)
