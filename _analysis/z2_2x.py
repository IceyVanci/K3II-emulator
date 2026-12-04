
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
hits = []
def on_code(uc, a, s, u):
    if a == 0x02712898:
        dst = uc.reg_read(UC_ARM_REG_R0)
        if 0x20000000 <= dst < 0x30000000:
            hits.append((c.ins, dst, uc.reg_read(UC_ARM_REG_R1),
                         uc.reg_read(UC_ARM_REG_R2), uc.reg_read(UC_ARM_REG_LR)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=8_000_000_000)
print("ins=%d stop=%s  copies into 0x2xxxxxxx: %d" % (s["instructions"], s["stop_reason"], len(hits)))
for x in hits[:12]:
    print("   ins=%-12d dst=0x%08X src=0x%08X len=0x%X lr=0x%08X" % x)
# 覆盖范围
if hits:
    lo = min(h[1] for h in hits); hi = max(h[1] + h[3] for h in hits)
    print("range: 0x%08X .. 0x%08X  (%.2f MB)" % (lo, hi, (hi-lo)/1048576.0))
