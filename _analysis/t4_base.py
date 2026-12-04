
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
rec = collections.Counter()
first = []
def on_code(uc, address, size, user):
    if address == 0x0256FC9C:
        base = uc.reg_read(UC_ARM_REG_R0)
        rec[base] += 1
        if len(first) < 4:
            first.append((c.ins, hex(base or 0)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
print("base addresses polled:", [(hex(k), v) for k, v in rec.most_common(4)])
print("first hits:", first)
