
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
LO, HI = 0x409F8040, 0x409F8048
log = []
def on_w(uc, access, address, size, value, user):
    if address < HI and address + size > LO:
        # 读出改动后的这个字节
        try:
            b = int.from_bytes(uc.mem_read(0x409F8008 + 0x3B, 1), "little")
        except Exception:
            b = -1
        log.append((c.ins, address, size, value, uc.reg_read(UC_ARM_REG_PC), b))
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=6_000_000_000)
print("elapsed %.1fs ins=%d stop=%s  overlapping writes: %d" % (
    time.time()-t0, s["instructions"], s["stop_reason"], len(log)))
for x in log[:24]:
    print("   ins=%-12d [0x%08X] size=%d val=0x%X pc=0x%08X  byte_after=0x%02X" % x)
print("   ... last 3:")
for x in log[-3:]:
    print("   ins=%-12d [0x%08X] size=%d val=0x%X pc=0x%08X  byte_after=0x%02X" % x)
