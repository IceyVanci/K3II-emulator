
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
big = []
def on_code(uc, a, s, u):
    if a == 0x02712898:
        ln = uc.reg_read(UC_ARM_REG_R2)
        if ln > 0x800:
            big.append((c.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1),
                        ln, uc.reg_read(UC_ARM_REG_LR)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=8_000_000_000)
print("ins=%d stop=%s  big memcpy calls: %d" % (s["instructions"], s["stop_reason"], len(big)))
for x in big[:10]:
    print("   ins=%-12d dst=0x%08X src=0x%08X len=0x%X (%.2f MB) lr=0x%08X" % (
        x[0], x[1], x[2], x[3], x[3]/1048576.0, x[4]))
