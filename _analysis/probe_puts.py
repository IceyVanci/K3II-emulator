
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def mk(tag):
    def h(uc, addr, size, user):
        if len(ev) < 12:
            ev.append((tag, cpu.ins, uc.reg_read(A.UC_ARM_REG_LR), uc.reg_read(A.UC_ARM_REG_R0)))
    return h
for a, t in ((0x027073A4,"puts"), (0x027073EC,"printf")):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk(t), begin=a, end=a)
st = cpu.run(max_ins=900000)
print("ins=%d console=%r" % (st["instructions"], st["console"]))
for e in ev:
    print("  %-7s ins=%-8d lr=%08X r0=%08X" % e)
