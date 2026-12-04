
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
rec = collections.Counter()
def on_code(uc, address, size, user):
    if address == 0x0256F800:      # ldr r0,[r0,#0x24]
        base = uc.reg_read(UC_ARM_REG_R0)
        try: v = int.from_bytes(uc.mem_read(base + 0x24, 4), "little")
        except Exception: v = None
        rec[(base, v)] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))
print("(base, value@+0x24) at 0x0256F800:")
for k, n in rec.most_common(6):
    print("   base=0x%08X v=0x%08X  x%d" % (k[0], k[1] if k[1] is not None else 0, n))
