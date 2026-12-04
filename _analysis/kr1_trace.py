
import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin","rb").read()
c = Cpu(IMG, mode="strict", with_devices=True)
uc = c.mu
rec = []
def on_code(uc, address, size, user):
    lr = uc.reg_read(UC_ARM_REG_LR); sp = uc.reg_read(UC_ARM_REG_SP)
    r0 = uc.reg_read(UC_ARM_REG_R0)
    rec.append((c.ins, address, lr, sp, r0))
uc.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=0x02518000, end=0x02519000)
c.timer_enable = True
t0 = time.time()
st = c.run(max_ins=16_600_000)
print("elapsed=%.1fs stop=%s ins=%d" % (time.time()-t0, st["stop_reason"], st["instructions"]))
print("records in 0x02518000-0x02519000:", len(rec))
for ins, pc, lr, sp, r0 in rec[:80]:
    print("  ins=%-10d pc=0x%08X lr=0x%08X sp=0x%08X r0=0x%08X" % (ins, pc, lr, sp, r0))
print("...tail:")
for ins, pc, lr, sp, r0 in rec[-20:]:
    print("  ins=%-10d pc=0x%08X lr=0x%08X sp=0x%08X r0=0x%08X" % (ins, pc, lr, sp, r0))
