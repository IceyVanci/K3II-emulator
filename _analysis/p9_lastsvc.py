
import sys, json
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

SVC = 0x02000008
log = []
def on_svc(uc, address, size, user):
    if address != SVC:
        return
    log.append((cpu.ins,
                uc.reg_read(UC_ARM_REG_LR),
                uc.reg_read(UC_ARM_REG_R7),
                uc.reg_read(UC_ARM_REG_R0),
                uc.reg_read(UC_ARM_REG_R1),
                uc.reg_read(UC_ARM_REG_R2)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_svc)

st = cpu.run(max_ins=4000000)
print("STOP", st["stop_reason"], "ins", st["instructions"], "svc", len(log))
print("last 40 SVC (ins, lr=caller, r7=sysno, r0,r1,r2):")
for rec in log[-40:]:
    print("  ins=%-9d lr=0x%08X r7=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X" % rec)
print()
from collections import Counter
c = Counter(r[2] & 0xFF for r in log)
print("syscall number histogram (low byte of r7):")
for k, v in sorted(c.items()):
    print("  0x%02X : %d" % (k, v))
