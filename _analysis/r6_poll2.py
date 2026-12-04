
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
seen = collections.Counter()
info = []
def on_read(uc, access, address, size, value, user):
    pc = uc.reg_read(UC_ARM_REG_PC)
    if pc == 0x026CA980 and c.ins > 15_000_000:
        v = int.from_bytes(uc.mem_read(address, size), "little")
        seen[(address, size, v)] += 1
        if len(info) < 5:
            info.append((c.ins, address, size, v))
c.mu.hook_add(UC_HOOK_MEM_READ, on_read)
s = c.run(max_ins=20000000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
print("polled byte reads at 0x026CA980 (last 5M):")
for k, v in seen.most_common(6):
    print("   addr=0x%08X size=%d value=0x%02X  count=%d" % (k[0], k[1], k[2], v))
print("samples:", info)
