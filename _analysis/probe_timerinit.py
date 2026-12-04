
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
hits = []
def h(uc, addr, size, user):
    hits.append((cpu.ins, addr, uc.reg_read(A.UC_ARM_REG_LR), uc.reg_read(A.UC_ARM_REG_R0)))
for a in (0x02128344, 0x021283EC):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=a, end=a)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("timer/clock init hits:", len(hits))
for e in hits[:10]:
    print("   ins=%d pc=%08X lr=%08X r0=%08X" % e)
