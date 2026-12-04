
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
GATE = 0x02544CB8
hits = []
def on_code(uc, address, size, user):
    if address == GATE:
        hits.append((cpu.ins, uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R0),
                     uc.reg_read(UC_ARM_REG_R2), uc.reg_read(UC_ARM_REG_LR)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "gate calls", len(hits))
print()
print("last 12 gate calls (ins, key r1, argblock r0, r2, lr):")
for h in hits[-12:]:
    print("   ins=%-9d key=0x%08X r0=0x%08X r2=0x%08X lr=0x%08X" % h)
print()
from collections import Counter
c = Counter(h[1] for h in hits)
print("count of key 0x80580100:", c.get(0x80580100))
print("occurrences:")
for h in hits:
    if h[1] == 0x80580100:
        print("   ins=%-9d r0=0x%08X r2=0x%08X lr=0x%08X" % (h[0], h[2], h[3], h[4]))
print()
print("all distinct keys with count (top 20):")
for k, v in c.most_common(20):
    print("   0x%08X : %d" % (k, v))
